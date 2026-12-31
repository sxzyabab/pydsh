'所有者决定与壳层提示。关闭设置页后提示仍在'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .远程连接控制器 import 变化事件
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from . import 远程连接

__all__=['配对审批','审批状态']


@数据类
class 审批状态:
    '配对审批的一份状态'
    可用:bool=False
    是否忙碌:bool=False
    提示:object=None
    序号:int=0


class 配对审批:
    '串行化所有者决定；访问收回后忽略结果。不用 AbortSignal，用 活着 标志'
    def __init__(自身,远程:远程连接,已确认:可调用,上下文:上下文):
        '已确认在列表里摘掉已决申请'
        自身.远程=远程
        自身.已确认=已确认
        自身.上下文=上下文
        自身.状态=审批状态()
        自身.活着=False

    def 读快照(自身)->审批状态:
        '当前状态。两次变化之间是同一个对象'
        return 自身.状态

    def 激活(自身):
        自身.活着=True
        自身.状态.可用=True
        自身.上下文.广播(变化事件)

    def 决定(自身,标识:object,决定:str):
        if not 自身.活着 or 自身.状态.是否忙碌:
            return
        自身.状态.是否忙碌=True
        自身.状态.提示=None
        自身.上下文.广播(变化事件)
        提示='failed'
        try:
            结果=自身.远程.decidePairing(标识,决定)
            if isinstance(结果,dict) and 结果.get('ok'):
                提示=结果.get('value')
            elif isinstance(结果,str):
                提示=结果
        except Exception:
            提示='failed'
        if not 自身.活着:
            return
        if 提示!='failed':
            自身.已确认(标识)
        if not 自身.活着:
            return
        自身.状态.可用=True
        自身.状态.是否忙碌=False
        自身.状态.提示=提示
        自身.状态.序号=自身.状态.序号+1
        自身.上下文.广播(变化事件)

    def 拆除(自身):
        自身.活着=False
        自身.状态.可用=False
        自身.状态.是否忙碌=False
        自身.状态.提示=None
        自身.上下文.广播(变化事件)
