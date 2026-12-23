'设置控制器远程错误'
from __future__ import annotations
from .异常 import 远程错误

__all__=['远程错误','远程错误消息']

def 远程错误消息(错误:object)->str:
    '把错误收成字符串'
    return str(错误)
