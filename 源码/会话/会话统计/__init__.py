'注册 `sessionStats` 投影单元'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import 投影
lazy from .投影 import 会话统计投影定义
if 仅类型检查:
    from ...依赖.cordis import 上下文

包名='@deepseek-ai/dsh-session-stats'

__all__=['会话统计插件']

class 会话统计插件:
    '向 sessionProjections 登记 sessionStats 单元'
    依赖=['sessionProjections']

    def __init__(自身,上下文:上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        '把单元登记到投影注册表'
        上下文=自身.上下文
        上下文.sessionProjections.登记(会话统计投影定义)

default=会话统计插件
