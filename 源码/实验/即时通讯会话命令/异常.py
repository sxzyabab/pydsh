'即时通讯会话命令包的错误'
from __future__ import annotations
__all__=['即时通讯会话命令错误']

class 即时通讯会话命令错误(Exception):
    '一条会话命令的应答无法完成'
    def __init__(自身,消息:str):
        '消息给人看'
        super().__init__(消息)
