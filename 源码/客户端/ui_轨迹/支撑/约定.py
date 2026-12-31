'轨迹目标的契约：引擎读的信封、视图定义与登记入口'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .快照构建 import 轨迹快照构建器
lazy from .轨迹节点 import 轨迹信封
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['轨迹信封','轨迹视图']


class 轨迹视图:
    '轨迹目标的视图定义。引擎按 target 认它，create 每会话造一份构建器'
    标识='trajectory'

    @staticmethod
    def 聚焦调用标识(调用标识:object)->object:
        '点名看某次调用时原样带过去，视图自己按调用标识找记录'
        return 调用标识

    @staticmethod
    def 新建构建器()->轨迹快照构建器:
        '每个会话目标一份新的构建器'
        return 轨迹快照构建器()

    @staticmethod
    def 登记(上下文:上下文):
        '登记舞台向的轨迹目标构建器'
        上下文.uiConversation.views.register(轨迹视图.定义())

    @classmethod
    def 定义(类)->dict:
        '交一份引擎读的视图定义'
        return {
            'target':类.标识,
            'toolCallFocus':类.聚焦调用标识,
            'create':类.新建构建器,
        }
