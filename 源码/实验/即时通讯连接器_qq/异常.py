'即时通讯连接器 qq 包的错误'
from __future__ import annotations
__all__=['即时通讯连接器qq错误']

class 即时通讯连接器qq错误(Exception):
    'QQ 机器人绑定或凭据检查失败'
    def __init__(自身,消息:str):
        '消息给人看'
        super().__init__(消息)
        自身.name='QqBindingError'
