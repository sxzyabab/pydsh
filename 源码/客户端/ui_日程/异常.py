'日程界面自己的异常'
from __future__ import annotations


class 日程错误(ValueError):
    '日程界面收到了不认识的记录种类、不认识的宿主失败码，或回合起点不合契约'


class 定时不变式错误(日程错误,RuntimeError):
    '定时描述读到了调用方已经证明过界的下标'

    def __init__(自身,消息:str):
        '记下违反的不变式'
        super().__init__(消息)
