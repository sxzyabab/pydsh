'工作区文件失败。消息原样保留，判别看 code'
from __future__ import annotations

class 远程错误(Exception):
    '一次调用失败。附加信息做成属性，消息不做删改'
    def __init__(自身,错误码:str,消息:str,详情:dict,原因:BaseException|None=None):
        '原因只留在本进程，不进过线消息'
        super().__init__(消息)
        自身.name='RemoteError'#跨语言错误名，不随类名
        自身.code=错误码
        自身.message=消息
        自身.details=详情
        if 原因 is not None:
            自身.__cause__=原因
