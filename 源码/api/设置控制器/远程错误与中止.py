'设置控制器远程错误'
from __future__ import annotations
lazy from .异常 import 远程错误

__all__=['远程错误','远程错误消息工具']

class 远程错误消息工具:
    '把抛出值收成远程错误消息字符串'
    @staticmethod
    def 远程错误消息(错误:object)->str:
        '把错误收成字符串'
        return str(错误)
