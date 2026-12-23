from __future__ import annotations

class ssh沙盒错误(Exception):
    'SSH 沙箱应答非法'
    def __init__(自身,消息:str):
        '用原样英文消息构造'
        super().__init__(消息)
