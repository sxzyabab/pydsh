'共享弹窗的观看状态。提示留在弹窗外面'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from .触发 import 菜单位置
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['菜单状态','菜单存储','菜单变了']

菜单变了='context-menu/changed'#菜单状态变了，菜单存储广播


@数据类
class 菜单状态:
    '一次弹窗的观看状态'
    出现:int=0
    目标:object=None
    位置:object=None
    条目:tuple=()
    通知:object=None


class 菜单存储:
    '打开、换条目、关闭、提示都写成方法，变化用 context 广播'
    def __init__(自身,上下文:上下文):
        '状态就长在存储上'
        自身.上下文=上下文
        自身.状态=菜单状态(位置=菜单位置(0,0))

    def 读快照(自身)->菜单状态:
        '当前状态。两次变化之间是同一个对象'
        return 自身.状态

    def 打开(自身,目标:object,位置:菜单位置,条目列:object):
        '换一次出现。上一次的条目一起换掉'
        状态=自身.状态
        状态.出现=状态.出现+1
        状态.目标=目标
        状态.位置=位置
        状态.条目=tuple(条目列)
        自身.上下文.广播(菜单变了)

    def 换条目(自身,条目列:object):
        '换成这一份展示'
        自身.状态.条目=tuple(条目列)
        自身.上下文.广播(菜单变了)

    def 关闭(自身):
        '目标清空。提示另行清'
        状态=自身.状态
        状态.目标=None
        状态.条目=()
        自身.上下文.广播(菜单变了)

    def 提示(自身,通知:object):
        '写上或清掉覆盖层提示'
        自身.状态.通知=通知
        自身.上下文.广播(菜单变了)
