'''套件失败。目前只有 Kit 缺失这一路，消息里写明缺什么。没有 code。'''
from __future__ import annotations
__all__=['套件错误']

class 套件错误(NotImplementedError):
    '转换、渲染和重算不可用。这份环境没有 Kit'
    def __init__(自身,消息:str,原因:object=None):
        super().__init__(消息)
        if isinstance(原因,BaseException):
            自身.__cause__=原因
