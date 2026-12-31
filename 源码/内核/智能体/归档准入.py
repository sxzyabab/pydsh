'工作区注册表归档准入的 turn 族：会话自身智能体是否在回合中'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .状态词 import 运行中
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['归档准入工具']

class 归档准入工具:
    '工作区注册表归档准入的 turn 族'

    @staticmethod
    def 安装回合归档准入(上下文:上下文,查找:可调用):
        """在 workspace/session-activity 上报告 turn。
        查找按会话标识取在线智能体"""
        def 会话活动(载荷:dict,下一步:可调用)->object:
            '回合进行中则把 turn 接到瀑布结果前'
            智能体=查找(载荷['sessionId'])
            进行中=智能体 is not None and 智能体.状态==运行中
            其余=下一步()
            if not 进行中:
                return 其余
            return [{'kind':'turn'}]+list(其余)
        上下文.监听('workspace/session-activity',会话活动)
