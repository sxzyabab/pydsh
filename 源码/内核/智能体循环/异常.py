from __future__ import annotations

class 循环错误(Exception):
    '内核智能体循环包的异常基类'

class 中止错误(循环错误):
    '取消通道已中止'
    def __init__(自身,消息:str='已中止',种类:object=None):
        '用消息与可选控制流种类构造'
        super().__init__(消息)
        if 种类 is not None:
            自身.kind=种类#按结构识别，不做类型嗅探
