'可选的 DeepSeek 云端合成器，请求发往 /v1/tools/tts，音频为 24 kHz PCM。凭证经 deepseekAuth 先账号后 API 密钥；启用本身不发文本、不联系服务'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...账号.deepseek鉴权 import 鉴权错误,凭证非法
lazy from ...工具.超时 import 超时原因,空闲看门狗句柄

lazy from ..文本转语音 import 不可用原因,音频编码
lazy from ..文本转语音.类型 import (
    合成提供方信息,音频格式,合成提供方,可用性来源,可用性状态,
)
lazy from .可用性 import 凭据可用性
lazy from .异常 import (
    文本转语音深求错误,
    深求要登录,
    深求密钥无效,
    深求可重试,
    深求服务不可用,
)
lazy from .配置 import 合成配置
lazy from .请求 import (
    合成调用,
    凭证被拒,
    请求失败,
    音频流,
    传输错误,
    深求合成请求工具,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '文本转语音深求插件','语音接口路径','凭证种类','尝试顺序',
    '最大文本码元数','采样率','语音表','空闲超时码','读取块字节数',
]

语音接口路径='/v1/tools/tts'#凭证所属部署的源点之下就是这个路径

凭证种类=('account','api-key')#接口接受的凭证种类

尝试顺序=('account','api-key')#账号在前：它的部署默认是官方源点，API 密钥常配自定义端点

消费者名='text-to-speech-deepseek'#候选查询里的消费者名是线协议数据，与上游插件名一致

最大文本码元数=5000#接口按一个汉字算两个单位、一次请求一万单位计费，五千码元必定装得下

采样率=24000#接口 pcm 格式的采样率

语音表=('stella','tide')#stella 是女声默认，tide 是男声

空闲超时码='TTS_AUDIO_IDLE'#空闲看门狗的码，只在本包内用来认出是哪一段等待超时

读取块字节数=8192#PCM 没有帧头，块边界任意，大小只影响往返次数

class 深求合成工具:
    'DeepSeek 云端合成的凭证、可用性与音频读取'
    @staticmethod
    def 候选表(上下文:上下文,计费:str)->list:
        '按计费种类取候选，每个候选都绑好本次语音接口的端点'
        return 上下文.deepseekAuth.候选({
            'consumer':消费者名,
            'accepts':凭证种类,
            'billing':计费,
            'destination':{'path':语音接口路径},
        })

    @staticmethod
    def 未解析说明(候选:dict)->str:
        '配置里那条凭据读不出来时的诊断，不含凭据本身'
        原始原因=候选['error']
        原因说明=原始原因.message if isinstance(原始原因,鉴权错误) else str(原始原因)
        return 'DeepSeek 的 '+str(候选['kind'])+' '+str(候选['unresolved'])+' 无法解析：'+原因说明

    @staticmethod
    def 探测可用性(上下文:上下文)->可用性状态:
        '某种凭证已配置就是就绪；配置读不出来就是失败；全都没有就等用户登录'
        for 计费 in 尝试顺序:
            for 候选 in 深求合成工具.候选表(上下文,计费):
                if 'unresolved' in 候选:
                    return 可用性状态('failed',消息=深求合成工具.未解析说明(候选))
                if 候选['configured']():
                    return 可用性状态('ready')
        return 可用性状态('unavailable',原因=不可用原因)

    @staticmethod
    def 请求授权(上下文:上下文)->dict:
        '按尝试顺序取第一份能解析的授权；密钥被拒按密钥无效分类'
        for 计费 in 尝试顺序:
            for 候选 in 深求合成工具.候选表(上下文,计费):
                if 'unresolved' in 候选:
                    raise 文本转语音深求错误(深求合成工具.未解析说明(候选))
                try:
                    授权=候选['resolve']()
                except 凭证非法 as 错误:
                    raise 深求密钥无效(str(错误)) from 错误
                if 授权 is not None:
                    return 授权
        raise 深求要登录('云端语音合成需要 DeepSeek 账号登录或 DeepSeek API 密钥')

    @staticmethod
    def 音频块(响应:object):
        '逐块读出音频正文；正文结束即返回'
        while True:
            读出块=响应.read(读取块字节数)
            if len(读出块)==0:
                return
            yield 读出块

    @staticmethod
    def 读出音频(授权:dict,已开流:音频流,选项:dict):
        '按空闲上限逐块交出音频；服务端提前断流、读出错误与超时都分类'
        #空闲看门狗包住逐块读取
        响应=已开流.响应
        看门狗=空闲看门狗句柄.建立看门狗(选项['idleTimeoutMs'],空闲超时码)
        已收字节=0
        音频源=深求合成工具.音频块(响应)
        try:
            #超时与传输中断分别收成分类错误
            while True:
                try:
                    取出结果=看门狗.取下一块(音频源)
                except 超时原因 as 错误:
                    raise 深求可重试(
                        '云端语音合成在 '+str(选项['idleTimeoutMs'])+' 毫秒内没有送来下一块音频',
                    ) from 错误
                except 传输错误 as 错误:
                    if 'reject' in 授权:
                        授权['reject']()
                    raise 文本转语音深求错误(
                        '云端语音合成音频在收到 '+str(已收字节)+' 字节后中断：'+深求合成请求工具.描述传输错误(错误),
                    ) from 错误
                if 取出结果['done']:
                    break
                读出块=取出结果['value']
                已收字节=已收字节+len(读出块)
                yield 读出块
        finally:
            #关掉看门狗和连接；零字节在后面当服务错误
            看门狗.释放()
            响应.close()
            已开流.连接.close()
        if 已收字节==0:
            raise 文本转语音深求错误('云端语音合成没有返回任何音频')

    @staticmethod
    def 合成音频(上下文:上下文,选项:dict,输入:object):
        '把一次合成走完：授权、请求、读音频；每种失败都收成分类错误'
        授权=深求合成工具.请求授权(上下文)
        调用=合成调用(
            端点=授权['endpoint'],
            请求头=授权['headers'],
            文本=输入.文本,
            语音=输入.音色,
            空闲超时毫秒=选项['idleTimeoutMs'],
        )
        try:
            打开=深求合成请求工具.打开合成(调用)
        except 传输错误 as 错误:
            raise 深求服务不可用(
                '云端语音合成请求失败：'+深求合成请求工具.描述传输错误(错误),
            ) from 错误
        if isinstance(打开,音频流):
            yield from 深求合成工具.读出音频(授权,打开,选项)
            return
        if isinstance(打开,凭证被拒):
            if 授权['kind']=='api-key':
                raise 深求密钥无效('DeepSeek API 密钥被拒（'+打开.诊断+'）')
            if 'reject' in 授权:
                授权['reject']()
            raise 深求要登录('DeepSeek 账号登录被拒（'+打开.诊断+'）')
        if isinstance(打开,请求失败):
            raise 打开.失败类('云端语音合成失败：'+打开.诊断)
        raise ValueError('语音合成响应类型不认识：'+repr(打开))

class 文本转语音深求插件:
    '把云端合成器登记进 textToSpeech；凭证或账号服务变化时重探可用性'
    依赖=['textToSpeech','deepseekAuth']
    Config=合成配置

    def __init__(自身,上下文:上下文,配置值:合成配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记提供方，并挂上凭证变化的监听'
        上下文=自身.上下文
        选项=自身.配置值.转选项()
        def 检查()->可用性状态:
            '探测器不接参数，直接读当前凭证'
            return 深求合成工具.探测可用性(上下文)
        可用性=凭据可用性(检查)
        def 登记停止()->可调用:
            '停止只在拆除时跑；副作用体本身立即执行一次拿拆除器'
            return 可用性.停止
        上下文.副作用(登记停止,'文本转语音_deepseek：可用性')
        def 凭证变化(*_位置参数:object):
            '凭证事件只带凭据键，探测器自己重读全部候选'
            可用性.刷新()
        def 服务变化(*参数:object):
            '首参是派发上下文，服务名在参数里；只有账号服务出现或消失才影响可用性'
            if 'deepseekAccount' in 参数:
                可用性.刷新()
        上下文.监听('credentials/record-updated',凭证变化)
        上下文.监听('credentials/reference-updated',凭证变化)
        上下文.监听('internal/service',服务变化)
        def 挂()->可调用:
            '把云端提供方登记进注册表'
            def 合成(输入:object):
                '交给合成流程'
                return 深求合成工具.合成音频(上下文,选项,输入)
            return 上下文.textToSpeech.登记(合成提供方(
                合成提供方信息(
                    选项['providerId'],'DeepSeek','cloud',
                    音频格式(音频编码,采样率),最大文本码元数,语音表,
                ),
                合成,
                可用性来源(可用性.快照,可用性.订阅),
            ))
        上下文.副作用(挂,'文本转语音_deepseek：提供方')
        可用性.刷新()

default=文本转语音深求插件
