from __future__ import annotations

__all__=('浏览器操作运行时错误',)

class 浏览器操作运行时错误(Exception):
    '浏览器会话资源失败'
    def __init__(自身,消息:str):
        '用原样英文消息构造'
        super().__init__(消息)
