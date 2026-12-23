from __future__ import annotations
__all__=['编程式工具调用运行时错误']

class 编程式工具调用运行时错误(Exception):
    'PTC 运行时约定误用'
    def __init__(自身,消息:str):
        '记下失败说明'
        super().__init__(消息)
