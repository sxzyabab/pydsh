'会话查询 sqlite 失败'
from __future__ import annotations
lazy from ...基础设施.通用工具 import 去掉绝对路径

__all__=['会话查询sqlite错误']

class 会话查询sqlite错误(Exception):
    '会话查询 sqlite 模式包的异常基类'
    def __init__(自身,消息:str=''):
        '说明去掉绝对路径'
        干净=去掉绝对路径(消息)
        if 干净=='':
            干净='会话查询sqlite错误'
        super().__init__(干净)
