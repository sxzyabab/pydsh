from __future__ import annotations

class 终端bash错误(Exception):
    '本地 bash 终端配置或搭建非法'
    def __init__(自身,消息:str):
        super().__init__(消息)
