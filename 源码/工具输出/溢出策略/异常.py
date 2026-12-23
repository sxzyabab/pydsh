'溢出策略的失败'
from __future__ import annotations
__all__=['溢出策略错误']

class 溢出策略错误(Exception):
    '溢出策略加载或运行失败'
    def __init__(自身,消息:str):
        '消息给人看'
        super().__init__(消息)
