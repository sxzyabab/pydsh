'朗读的失败诊断。跨线失败的 code、message、details 是线协议字段，保持上游原文'
from __future__ import annotations
__all__=['朗读错误','朗读失败','消息不存在','计划过期','合成失败']


class 朗读错误(Exception):
    '朗读失败的基类。合成失败沿用文本转语音包的分类异常，由本包翻成线码'


class 朗读失败(朗读错误):
    '界面按 code 分恢复动作，所以码随异常一起走'
    def __init__(自身,code:str,message:str,details:dict|None=None):
        '记下码、说明与详情'
        super().__init__(message)
        自身.code=code
        自身.message=message
        自身.details={} if details is None else details


class 消息不存在(朗读失败):
    '会话的已存日志里没有这条助手消息'
    def __init__(自身,说明:str):
        '码与 reason 都固定'
        super().__init__('readAloud/message-not-found',说明,{'reason':'message-not-found'})


class 计划过期(朗读失败):
    '分段或音色在当前配置下不再成立，重新取一次计划即可'
    def __init__(自身,原因:str,说明:str):
        '原因区分范围不符与音色不在表里'
        super().__init__('readAloud/stale-plan',说明,{'reason':原因})


class 合成失败(朗读失败):
    '合成没有完成。提供方分了类时，码落在 details 里'
    def __init__(自身,说明:str,失败码:str|None=None):
        '详情总是带一句 reason，分类码只在有分类时写'
        if 失败码 is None:
            详情={'reason':说明}
        else:
            详情={'reason':说明,'code':失败码}
        super().__init__('readAloud/synthesis-failed',说明,详情)
