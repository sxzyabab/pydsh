'把抛出值收成失败文本'
from __future__ import annotations
__all__=['渲染抛出']

def 渲染抛出(错误:object)->str:
    """永不抛：优先 stack，其次 message，再 String()。
    读这些属性可能跑脚本代码；若那代码自己抛，返回固定标签
    """
    try:
        栈=getattr(错误,'stack',None)
        if type(栈) is str and len(栈)>0:
            return 栈
        消息=getattr(错误,'message',None)
        if type(消息) is str and len(消息)>0:
            return 消息
        return str(错误)
    except (TypeError,ValueError,AttributeError):
        return '[unrenderable thrown value]'
