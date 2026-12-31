'登记官方插件卡片正文和目录 Remote'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .卡片 import 目录变了
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['目录状态','目录存储','目录变了']


@数据类
class 目录状态:
    '按插件名记住的目录文本'
    目录表:dict


class 目录存储:
    '插件目录文本的唯一所有者。变化用 context 广播'
    事件名=目录变了

    def __init__(自身,上下文:上下文):
        '从空表开始'
        自身.上下文=上下文
        自身.状态=目录状态({})

    def 读快照(自身)->dict:
        '当前表'
        return 自身.状态.目录表

    def 设(自身,表:dict):
        '换一份表'
        自身.状态.目录表=表
        自身.上下文.广播(自身.事件名)


