'阅读状态的失败。说明是中文'
from __future__ import annotations
__all__=['会话状态错误','会话状态不可用错误','会话状态未找到错误']

class 会话状态错误(Exception):
    '阅读记录缺失或暂时写不进去'
    def __init__(自身,消息:str,详情:dict|None=None,原因:object|None=None):
        '详情里的 sessionId 仍是上游字段名'
        super().__init__(消息)
        自身.详情={} if 详情 is None else 详情
        if 原因 is not None:
            自身.__cause__=原因

class 会话状态不可用错误(会话状态错误):
    '阅读记录暂时写不进去'

class 会话状态未找到错误(会话状态错误):
    '会话已经不存在'
