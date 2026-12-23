'动画包的全部失败。消息给人看，原因留在异常链上'
from __future__ import annotations

class 动画错误(Exception):
    '动画包所有失败的基类。原因是底下那次失败时挂上'

    def __init__(自身,消息:str,原因:object=None):
        '记下消息与成因'
        super().__init__(消息)
        自身.message=消息#可读的消息
        自身.cause=原因
        if isinstance(原因,BaseException):
            自身.__cause__=原因

class 动画师已退出错误(动画错误):
    '动画师进程不在跑，或已经退出，这条指令没有送达'

class 动画师拒绝错误(动画错误):
    '动画师收到并明确拒绝了这条指令。消息是它写回来的那一行说明'

class 动画师诊断错误(动画错误):
    '动画师在标准误上报告的原生诊断。消息是那行原文'

__all__=['动画错误','动画师已退出错误','动画师拒绝错误','动画师诊断错误']
