'''朗读的宿主服务：在已存会话日志里定位一条助手消息，把回复压成朗读文本、切成段，
再逐段交给 textToSpeech 合成。界面按播放进度一段一段来要，所以听者没走到的文本不会被提交。
朗读不写会话事件，也不参与任何模型请求。
'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import base64
lazy from bisect import bisect_right as 右侧插入点
lazy from dataclasses import dataclass as 数据类
lazy from ...依赖.cordis import 服务
lazy from ..文本转语音 import (
    文本转语音错误,
    登录必需,
    密钥无效,
    额度用尽,
    服务不可用,
    文本被拒,
    合成请求,
    选择补丁,
)
lazy from .异常 import 消息不存在,计划过期,合成失败
lazy from .分段 import 分段规则,朗读分段工具
lazy from .消息 import 回复查找工具,窗口事件数
lazy from .配置 import 朗读配置
lazy from .语音文本 import 语音文本工具
lazy from ...会话.会话持久化 import 会话持久化未找到错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .消息 import 回复记录

__all__=[
    '朗读服务','帧毫秒','样本字节','样本句表','缺省样本句',
    '朗读状态','合成能力','朗读计划','朗读目标','合成段请求','试听请求','音频帧',
]

帧毫秒=200#一帧音频的时长。200 毫秒一帧，播放端排队不碎，整段也不会一次占满内存
样本字节=2#16 位单声道 PCM 每样本两字节

样本句表=frozendict({
    'zh':'你好，这是语音朗读的试听。',
    'en':'Hello, this is how read aloud sounds.',
    'ja':'こんにちは、読み上げの試聴です。',
})#试听句由宿主拥有，界面没办法让别人说别的话

缺省样本句='Hello, this is how read aloud sounds.'#没有对应语的试听句


@数据类(frozen=True)
class 合成能力:
    '当前提供方能用的音色与采样率'
    音色:tuple
    当前音色:str
    采样率:int


@数据类(frozen=True)
class 朗读状态:
    '此刻能不能读'
    状态:str
    合成:合成能力|None=None


@数据类(frozen=True)
class 朗读目标:
    '要读的那条助手消息'
    会话标识:str
    消息标识:str


@数据类(frozen=True)
class 朗读计划:
    '一条消息切好的段与合成参数'
    序号:int
    段表:tuple
    调度毫秒:int
    采样率:int
    音色:str


@数据类(frozen=True)
class 合成段请求:
    '按计划合成其中一段'
    会话标识:str
    消息标识:str
    序号:int
    音色:str
    起点:int
    终点:int


@数据类(frozen=True)
class 试听请求:
    '试听一个音色'
    音色:str
    语言:str


@数据类(frozen=True)
class 音频帧:
    '一帧 base64 PCM'
    pcm基64:str


class 朗读服务(服务):
    '实验性的朗读能力。每条方法都按会话读已存日志，不激活智能体、不追加事件'
    依赖=['textToSpeech','sessions','sessionPersistence']
    Config=朗读配置

    def __init__(自身,上下文:上下文,配置值:朗读配置|None=None):
        '登记 readAloud。加载器已按 Config 校验成模型，这里直接收下'
        super().__init__(上下文,'readAloud')
        自身.上下文=上下文
        自身.配置=朗读配置() if 配置值 is None else 配置值

    def 当前状态(自身)->朗读状态:
        '此刻能不能读、有哪些音色。界面按需读这一份，不必维持一条状态流'
        return 自身.状态(自身.上下文.textToSpeech.快照())

    def 配置音色(自身,音色:str):
        '把音色存到宿主，之后的朗读都用它'
        自身.上下文.textToSpeech.配置选择(选择补丁(音色))

    def 做计划(自身,目标:朗读目标)->朗读计划:
        '定位消息、压成朗读文本、切成段；文本一步都不离开宿主'
        提供方=自身.当前提供方()
        回复=自身.读取(目标,None)
        段表=朗读分段工具.切成段(语音文本工具.语音文本(回复.正文),自身.规则(提供方))
        return 朗读计划(
            回复.序号,tuple(段表),int(自身.配置.调度秒*1000),
            提供方.音频.采样率,提供方.音色偏好,
        )

    def 合成(自身,请求:合成段请求):
        '''按计划里的一段合成音频帧。

        范围必须仍是这条消息的一个段、音色必须仍在提供方表里：改了配置之后旧计划会被拒绝，
        客户端就没法让别人说出来计划之外的文本
        '''
        提供方=自身.当前提供方()
        文本=语音文本工具.语音文本(自身.读取(朗读目标(请求.会话标识,请求.消息标识),请求.序号).正文)
        对上=False
        for 段 in 朗读分段工具.切成段(文本,自身.规则(提供方)):
            if 段.起点==请求.起点 and 段.终点==请求.终点:
                对上=True
                break
        if not 对上:
            raise 计划过期('range-mismatch','这段不是这条消息的一个分段')
        if 请求.音色 not in 提供方.音色:
            raise 计划过期('voice-not-offered','提供方不提供这段计划使用的音色')
        前缀=朗读分段工具.码元前缀(文本)
        起点=右侧插入点(前缀,请求.起点)-1
        终点=右侧插入点(前缀,请求.终点)-1
        字符表=list(文本)
        yield from 自身.朗读(提供方,''.join(字符表[起点:终点]),请求.音色)

    def 试听(自身,请求:试听请求):
        '用宿主自有的句子试听一个音色，让听者比较音色'
        yield from 自身.朗读(自身.当前提供方(),自身.样本句(请求.语言),请求.音色)

    def 状态(自身,快照:object)->朗读状态:
        '选中的提供方没登记就不可用；它的可用性阶段决定能不能读'
        提供方=自身.选定(快照)
        if 提供方 is None:
            return 朗读状态('unavailable')
        阶段=提供方.可用性.阶段
        if 阶段=='ready':
            状态='ready'
        elif 阶段=='unavailable':
            状态='sign-in-required'#提供方缺凭证，界面据此引导登录
        else:
            状态='unavailable'
        return 朗读状态(状态,合成能力(提供方.音色,提供方.音色偏好,提供方.音频.采样率))

    def 选定(自身,快照:object)->object:
        '快照里被配置选中的那个提供方；没有就是 None'
        for 提供方 in 快照.提供方:
            if 提供方.标识==快照.选中:
                return 提供方
        return None

    def 当前提供方(自身)->object:
        '配置的提供方没登记就是分类失败，朗读无法开始'
        快照=自身.上下文.textToSpeech.快照()
        提供方=自身.选定(快照)
        if 提供方 is None:
            raise 合成失败(f'语音合成提供方不可用：{快照.选中}','service-unavailable')
        return 提供方

    def 规则(自身,提供方:object)->分段规则:
        '一段按配置的秒数收口，最长不超过提供方一次的码元上限'
        return 分段规则(int(自身.配置.分段秒*1000),提供方.最大码元)

    def 读取(自身,目标:朗读目标,序号:int|None)->回复记录:
        '读这条消息；序号给了就按序号读那一条，读不到就是消息不存在'
        if 序号 is None:
            会话=自身.上下文.sessions.获取(目标.会话标识)
            try:
                if 会话 is not None:
                    自身.上下文.sessions.落盘(会话)
                    日志长度=会话.seq
                句柄=自身.上下文.sessionPersistence.打开(目标.会话标识,'read')
                with 句柄:
                    if 日志长度 is not None:
                        停止位=日志长度
                        回复=None
                        while 停止位>0:
                            起点=max(0,停止位-窗口事件数)
                            事件表=句柄.读取事件切片(起点,停止位-起点)['events']
                            找到=回复查找工具.回复在(事件表,目标.消息标识)
                            if 找到 is not None:
                                回复=找到
                                break
                            停止位=停止位-窗口事件数
                    else:
                        起点=0
                        回复=None
                        while True:
                            事件表=句柄.读取事件切片(起点,窗口事件数)['events']
                            找到=回复查找工具.回复在(事件表,目标.消息标识)
                            if 找到 is not None or len(事件表)<窗口事件数:
                                回复=找到
                                break
                            起点=起点+窗口事件数
            except 会话持久化未找到错误:
                回复=None
        else:
            try:
                句柄=自身.上下文.sessionPersistence.打开(目标.会话标识,'read')
            except 会话持久化未找到错误:
                回复=None
            else:
                with 句柄:
                    回复=回复查找工具.回复在(句柄.读取事件切片(序号,1)['events'],目标.消息标识)
        if 回复 is None:
            raise 消息不存在('会话里没有这条助手消息')
        return 回复

    def 朗读(自身,提供方:object,文本:str,音色:str):
        '一次合成切成一帧一帧的整样本；失败按提供方的分类翻成线上码'
        帧字节数=int(round(提供方.音频.采样率*帧毫秒/1000))*样本字节
        try:
            规格=自身.上下文.textToSpeech.解析(合成请求(文本,音色))
            缓冲=bytes()
            for 音频块 in 自身.上下文.textToSpeech.合成(规格):
                缓冲=缓冲+bytes(音频块)
                偏移=0
                while len(缓冲)-偏移>=帧字节数:
                    yield 音频帧(base64.b64encode(缓冲[偏移:偏移+帧字节数]).decode('ascii'))
                    偏移=偏移+帧字节数
                缓冲=缓冲[偏移:]
            整样本长=len(缓冲)-len(缓冲)%2
            if 整样本长>0:
                yield 音频帧(base64.b64encode(缓冲[:整样本长]).decode('ascii'))
        except 文本转语音错误 as 错误:
            #可重试一类把限流、过载与超时合并成一个类，分不出更细的码，统一按 service-error 报
            if isinstance(错误,登录必需):
                码='sign-in-required'
            elif isinstance(错误,密钥无效):
                码='api-key-invalid'
            elif isinstance(错误,额度用尽):
                码='quota-exceeded'
            elif isinstance(错误,服务不可用):
                码='service-unavailable'
            elif isinstance(错误,文本被拒):
                码='text-rejected'
            else:
                码='service-error'
            raise 合成失败(str(错误),码) from 错误

    def 样本句(自身,语言:str)->str:
        '试听句。没有对应语的句子就听英文那句'
        if 语言 in 样本句表:
            return 样本句表[语言]
        return 缺省样本句
