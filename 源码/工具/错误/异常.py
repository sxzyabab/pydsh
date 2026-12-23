'预期失败的基类。稳定 code 给工具结果、重试和回放路由，不靠解析消息'
from __future__ import annotations
__all__=['预期失败']

class 预期失败(Exception):
    '消息给人看，code 给机器路由。子类的 name 是构造它的类名。code 与 name 是工具结果的落盘键，按线协议保持英文'
    def __init__(自身,消息:str,错误码:str,原因:BaseException|None=None):
        '记下 code 与 message，name 取构造它的类名，原因链到 __cause__'
        super().__init__(消息)
        自身.code=错误码#工具结果、重试与回放按它路由，不解析消息
        自身.message=消息#只读 args 的调用方拿不到 message，这里补一份同源副本
        自身.name=type(自身).__name__#取构造它的类名，子类实例不能落到基类名上
        if isinstance(原因,BaseException):
            自身.__cause__=原因#__cause__ 只接受异常，其它因由的形态不搬到这里
