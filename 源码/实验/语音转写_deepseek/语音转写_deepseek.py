'''可选的 DeepSeek 云端语音转写器。每段录音发往 /v1/tools/asr，
凭证经 deepseekAuth 先取账号登录、再取 API 密钥。启用本身不发音频、不联系服务。'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...账号.deepseek鉴权 import 凭证非法
lazy from ...基础设施.通用工具 import 当前毫秒
lazy from .可用性 import 不可用原因,凭据可用性
lazy from .异常 import (
    语音转写深求错误,
    深求要登录,
    深求密钥无效,
)
lazy from .配置 import 转写配置
lazy from .请求 import (
    识别调用,
    识别文本,
    凭证被拒,
    请求失败,
    深求转写请求工具,
)
lazy from .音频 import 深求转写音频工具
lazy from ..语音转写.类型 import 提供方信息,准备状态,语音提供方,语音准备,转写结果
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..语音转写.类型 import 语音输入

__all__=[
    '语音转写_deepseek插件','语音接口路径','凭证种类','尝试顺序','消费者名','日志标签',
]

语音接口路径='/v1/tools/asr'#凭证所属部署的源点之下就是这个路径

凭证种类=('account','api-key')#接口接受的凭证种类

尝试顺序=('account','api-key')#账号在前：它的部署默认是官方源点，API 密钥常配自定义端点

消费者名='speech-to-text-deepseek'#候选查询里的消费者名是线协议数据，与上游插件名一致

日志标签='[speech-to-text-deepseek]'#诊断前缀，与上游一致

class 深求转写工具:
    'DeepSeek 云端转写的凭证、准备状态与一次转写'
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
        前段='DeepSeek 的 '+str(候选['kind'])+' '+str(候选['unresolved'])
        return 前段+' 无法解析：'+str(候选['error'])

    @staticmethod
    def 探测准备状态(上下文:上下文)->准备状态:
        '某种凭证已配置就是就绪；配置读不出来就是失败；全都没有就等用户登录'
        for 计费 in 尝试顺序:
            for 候选 in 深求转写工具.候选表(上下文,计费):
                if 'unresolved' in 候选:
                    return 准备状态('failed',消息=深求转写工具.未解析说明(候选))
                if 候选['configured']():
                    return 准备状态('ready')
        return 准备状态('unavailable',原因=不可用原因)

    @staticmethod
    def 请求授权(上下文:上下文)->dict:
        '按尝试顺序取第一份能解析的授权；密钥被拒按密钥无效分类'
        for 计费 in 尝试顺序:
            for 候选 in 深求转写工具.候选表(上下文,计费):
                if 'unresolved' in 候选:
                    raise 语音转写深求错误(深求转写工具.未解析说明(候选))
                try:
                    授权=候选['resolve']()
                except 凭证非法 as 错误:
                    raise 深求密钥无效(str(错误)) from 错误
                if 授权 is not None:
                    return 授权
        raise 深求要登录('云端语音转写需要 DeepSeek 账号登录或 DeepSeek API 密钥')

    @staticmethod
    def 转写一次(上下文:上下文,选项:dict,输入:语音输入)->转写结果:
        '把一次转写走完：校验录音、授权、请求；每种失败都收成分类错误'
        开始=当前毫秒()
        秒=深求转写音频工具.录音秒数(输入.音频,选项['maxDurationSeconds'],选项['maxRequestBytes'])
        分段=深求转写音频工具.分段编码(输入.音频)
        授权=深求转写工具.请求授权(上下文)
        调用=识别调用(
            端点=授权['endpoint'],
            请求头=授权['headers'],
            正文=分段.正文,
            内容类型=分段.内容类型,
            超时毫秒=选项['timeoutMs'],
            响应上限字节=选项['maxResponseBytes'],
        )
        #打开识别把连接与读取失败都收成结果，这里只按结果分派
        结果=深求转写请求工具.打开识别(调用)
        if isinstance(结果,识别文本):
            音频秒=秒 if 结果.时长毫秒 is None else 结果.时长毫秒/1000
            return 转写结果(结果.文本,音频秒,(当前毫秒()-开始)/1000)
        if isinstance(结果,凭证被拒):
            上下文.日志.警告(
                日志标签,语音接口路径+' 拒绝了 '+授权['kind']+' 凭证：'+结果.诊断,
            )
            if 授权['kind']=='api-key':
                raise 深求密钥无效('DeepSeek API 密钥被拒（'+结果.诊断+'）')
            if 'reject' in 授权:#账号种类才带撤销回调，撤销后下次请求要重新登录
                授权['reject']()
            raise 深求要登录('DeepSeek 账号登录被拒（'+结果.诊断+'）')
        if isinstance(结果,请求失败):
            上下文.日志.警告(日志标签,语音接口路径+' 失败：'+结果.诊断)
            raise 结果.失败类('云端语音转写失败：'+结果.诊断)
        raise TypeError('语音识别结果类型不认识：'+repr(结果))

class 语音转写_deepseek插件:
    '把云端识别器登记进 speechToText；凭证或账号服务变化时重探准备状态'
    依赖=['speechToText','deepseekAuth']
    Config=转写配置

    def __init__(自身,上下文:上下文,配置值:转写配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记提供方，并挂上凭证变化的监听'
        上下文=自身.上下文
        选项=自身.配置值.转选项()
        def 检查()->准备状态:
            '探测器不接参数，直接读当前凭证'
            return 深求转写工具.探测准备状态(上下文)
        可用性=凭据可用性(检查)
        def 登记停止()->可调用:
            '停止只在拆除时跑；副作用体本身立即执行一次拿拆除器'
            return 可用性.停止
        上下文.副作用(登记停止,'语音转写_deepseek：可用性')
        def 凭证变化(*_位置参数:object):
            '凭证事件只带凭据键，探测器自己重读全部候选'
            可用性.刷新()
        def 服务变化(*参数:object):
            '首参是派发上下文，服务名在参数里；只有账号服务出现或消失才影响准备状态'
            if 'deepseekAccount' in 参数:
                可用性.刷新()
        上下文.监听('credentials/record-updated',凭证变化)
        上下文.监听('credentials/reference-updated',凭证变化)
        上下文.监听('internal/service',服务变化)
        def 挂()->可调用:
            '把云端提供方登记进注册表'
            def 转写(输入:语音输入,信号:object=None)->转写结果:
                '交给转写流程'
                return 深求转写工具.转写一次(上下文,选项,输入)
            return 上下文.speechToText.登记(语音提供方(
                提供方信息(选项['providerId'],'DeepSeek','cloud',('auto',)),
                转写,
                语音准备(可用性.快照,可用性.订阅,可用性.准备,可用性.取消),
            ))
        上下文.副作用(挂,'语音转写_deepseek：提供方')
        可用性.刷新()

default=语音转写_deepseek插件
