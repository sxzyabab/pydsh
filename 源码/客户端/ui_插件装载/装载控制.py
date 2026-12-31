'经 pluginManager 读写 profile 里的插件，并记下安装对话框'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .装载存储 import 装载快照,安装状态
lazy from .装载控制规格 import 装载控制查询
lazy from .装载刷新面 import 装载刷新面
lazy from .装载对话框面 import 装载对话框面
lazy from .装载结算面 import 装载结算面
lazy from .装载启停面 import 装载启停面
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['插件装载控制']


class 装载控制流程(装载刷新面,装载对话框面,装载结算面,装载启停面):
    '插件装载的流程推进与生命周期混入'


class 插件装载控制(装载控制流程,装载控制查询):
    '流程与只读查询合在一个控制器上'

    def __init__(自身,上下文:上下文):
        '上下文提供 pluginManager 与 pluginInventory'
        自身.上下文=上下文
        自身.状态=装载快照(安装=安装状态.新空闲())
        自身.飞行中=False
        自身.再跑=False
        自身.代次=0
        自身.已拆除=False
        自身.有缓存=False
        自身.待确认=None
        自身.请求=None
        自身.提示序号=0
        自身.注册表读取=None
        自身.临时注册表=False
        自身.注册表记忆=None
