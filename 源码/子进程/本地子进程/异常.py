from __future__ import annotations

class 本地子进程错误(Exception):
    '本地子进程或终端句柄失败'
    def __init__(自身,消息:str):
        '消息用中文，调用方会把它展示出来'
        super().__init__(消息)
