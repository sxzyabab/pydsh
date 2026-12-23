from __future__ import annotations
class 输出保留错误(Exception):
    '截留库入参或形态非法'
    def __init__(自身,消息:str):
        '用给定消息构造'
        super().__init__(消息)
