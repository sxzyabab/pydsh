'''朗读的宿主服务：在已存会话日志里定位一条助手消息，把回复压成朗读文本、切成段，
再逐段交给 textToSpeech 合成。界面按播放进度一段一段来要，所以听者没走到的文本不会被提交。
朗读不写会话事件，也不参与任何模型请求。
'''
import base64
from ...依赖.cordis import 服务
from ..文本转语音 import (
    文本转语音错误,
    登录必需,
    密钥无效,
    额度用尽,
    服务不可用,
    文本被拒,
)
from .异常 import 消息不存在,计划过期,合成失败
from .分段 import 分段规则,切成段,按码元切片
from .消息 import 读取回复,读取指定回复
from .帧 import 切帧
from .配置 import 配置
from .语音文本 import 语音文本

__all__=['朗读服务','帧毫秒','样本字节','样本句表','缺省样本句']

帧毫秒=200#一帧音频的时长。200 毫秒一帧，播放端排队不碎，整段也不会一次占满内存
样本字节=2#16 位单声道 PCM 每样本两字节

样本句表={
    'zh':'你好，这是语音朗读的试听。',
    'en':'Hello, this is how read aloud sounds.',
    'ja':'こんにちは、読み上げの試聴です。',
}#试听句由宿主拥有，界面没办法让别人说别的话

缺省样本句='Hello, this is how read aloud sounds.'#没有对应语的试听句


class 朗读服务(服务):
    '实验性的朗读能力。每条方法都按会话读已存日志，不激活智能体、不追加事件'
    依赖=['textToSpeech','sessions','sessionPersistence']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '登记 readAloud。加载器先按 Config 校验过，这里再归一一次，直接构造时也成立'
        super().__init__(上下文,'readAloud')
        自身.上下文=上下文
        自身.配置=配置.校验数据(配置值)

    def 当前状态(自身):
        '此刻能不能读、有哪些音色。界面按需读这一份，不必维持一条状态流'
        return 自身.状态(自身.上下文.textToSpeech.快照())

    def configure(自身,选择):
        '把音色存到宿主，之后的朗读都用它'
        自身.上下文.textToSpeech.配置选择({'voice':选择['voice']})

    def plan(自身,目标):
        '定位消息、压成朗读文本、切成段；文本一步都不离开宿主'
        提供方=自身.当前提供方()
        回复=自身.读取(目标,None)
        段表=切成段(语音文本(回复['markdown']),自身.规则(提供方))
        return {
            'seq':回复['seq'],
            'segments':[{'start':段.起点,'end':段.终点} for 段 in 段表],
            'dispatchBelowMs':int(自身.配置['dispatchBelowSeconds']*1000),
            'sampleRate':提供方['audio']['sampleRate'],
            'voice':提供方['voice'],
        }

    def synthesize(自身,请求):
        '''按计划里的一段合成音频帧。

        范围必须仍是这条消息的一个段、音色必须仍在提供方表里：改了配置之后旧计划会被拒绝，
        客户端就没法让别人说出来计划之外的文本
        '''
        提供方=自身.当前提供方()
        文本=语音文本(自身.读取(请求,请求['seq'])['markdown'])
        对上=False
        for 段 in 切成段(文本,自身.规则(提供方)):
            if 段.起点==请求['start'] and 段.终点==请求['end']:
                对上=True
                break
        if not 对上:
            raise 计划过期('range-mismatch','这段不是这条消息的一个分段')
        if 请求['voice'] not in 提供方['voices']:
            raise 计划过期('voice-not-offered','提供方不提供这段计划使用的音色')
        yield from 自身.朗读(提供方,按码元切片(文本,请求['start'],请求['end']),请求['voice'])

    def sample(自身,请求):
        '用宿主自有的句子试听一个音色，让听者比较音色'
        yield from 自身.朗读(自身.当前提供方(),自身.样本句(请求['language']),请求['voice'])

    def 状态(自身,快照):
        '选中的提供方没登记就不可用；它的可用性阶段决定能不能读'
        提供方=自身.选定(快照)
        if 提供方 is None:
            return {'state':'unavailable'}
        阶段=提供方['availability']['phase']
        if 阶段=='ready':
            状态='ready'
        elif 阶段=='unavailable':
            状态='sign-in-required'#提供方缺凭证，界面据此引导登录
        else:
            状态='unavailable'
        return {'state':状态,'synthesis':{
            'voices':list(提供方['voices']),
            'voice':提供方['voice'],
            'sampleRate':提供方['audio']['sampleRate'],
        }}

    def 选定(自身,快照):
        '快照里被配置选中的那个提供方；没有就是 None'
        for 提供方 in 快照['providers']:
            if 提供方['id']==快照['selected']:
                return 提供方
        return None

    def 当前提供方(自身):
        '配置的提供方没登记就是分类失败，朗读无法开始'
        快照=自身.上下文.textToSpeech.快照()
        提供方=自身.选定(快照)
        if 提供方 is None:
            raise 合成失败('语音合成提供方不可用：'+str(快照['selected']),'service-unavailable')
        return 提供方

    def 规则(自身,提供方):
        '一段按配置的秒数收口，最长不超过提供方一次的码元上限'
        return 分段规则(int(自身.配置['segmentSeconds']*1000),提供方['maxCharacters'])

    def 读取(自身,目标,序号):
        '读这条消息；序号给了就按序号读那一条，读不到就是消息不存在'
        if 序号 is None:
            回复=读取回复(自身.上下文,目标['sessionId'],目标['messageId'])
        else:
            回复=读取指定回复(自身.上下文,目标['sessionId'],目标['messageId'],序号)
        if 回复 is None:
            raise 消息不存在('会话里没有这条助手消息')
        return 回复

    def 朗读(自身,提供方,文本,音色):
        '一次合成切成一帧一帧的整样本；失败按提供方的分类翻成线上码'
        帧字节数=int(round(提供方['audio']['sampleRate']*帧毫秒/1000))*样本字节
        try:
            规格=自身.上下文.textToSpeech.解析({'text':文本,'voice':音色})
            for 帧 in 切帧(自身.上下文.textToSpeech.合成(规格),帧字节数):
                yield {'pcm':base64.b64encode(帧).decode('ascii')}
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

    def 样本句(自身,语言):
        '试听句。没有对应语的句子就听英文那句'
        if 语言 in 样本句表:
            return 样本句表[语言]
        return 缺省样本句
