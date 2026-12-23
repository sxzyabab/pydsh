from __future__ import annotations

class ssh助手运行时错误(Exception):
    'SSH 助手运行时拒绝继续'
    def __init__(自身,消息:str):
        '用中文消息构造'
        super().__init__(消息)
