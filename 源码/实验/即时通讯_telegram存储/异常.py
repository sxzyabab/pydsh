'即时通讯 telegram 存储包的错误。所有失败都从这里抛，调用方按类型分支'
from __future__ import annotations
__all__=['即时通讯telegram存储错误']

class 即时通讯telegram存储错误(Exception):
    '账号授权或账号状态的读写无法完成'
    def __init__(自身,消息:str):
        '消息给人看，点名账号或表'
        super().__init__(消息)
