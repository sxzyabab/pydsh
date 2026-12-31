'''Agent Teams 工具在边界的失败。

码只在这里出现：工具结果、回放与界面按 name 与 code 路由，领域层不带码。
码从领域类型映射产生，一个类型一个码'''
from __future__ import annotations
lazy from ...模型后端.llm import harness错误
lazy from ..智能体团队 import (
    团队根不可达,团队身份不足,团队未启用,团队目标不存在,
    团队参数非法,团队状态不允许,团队状态损坏,团队写入未确认,团队依赖缺席,
)

__all__=['工具团队错误','团队失败码工具']

_失败码表=(
    (团队根不可达,'TEAM_UNAUTHORIZED'),
    (团队身份不足,'TEAM_LEAD_REQUIRED'),
    (团队未启用,'TEAM_DISABLED'),
    (团队目标不存在,'TEAM_TASK_NOT_FOUND'),
    (团队参数非法,'TEAM_INVALID_ARGUMENT'),
    (团队状态不允许,'TEAM_TASK_STATE_CONFLICT'),
    (团队状态损坏,'TEAM_STATE_CORRUPT'),
    (团队写入未确认,'TEAM_TASK_PERSISTENCE_UNCONFIRMED'),
    (团队依赖缺席,'TEAM_UNAVAILABLE'),
)


class 工具团队错误(harness错误):
    '团队失败在工具边界的投影，保留 name 与 code 供工具结果落盘'
    def __init__(自身,消息:str,码:str):
        '码来自领域类型映射，或本层判定调用方上下文缺失'
        super().__init__(消息,码)
        自身.name='TeamToolError'


class 团队失败码工具:
    '把团队失败映射成工具结果里的稳定码'

    @staticmethod
    def 取团队失败码(错误:object)->str:
        '''把团队失败映射成工具结果里的稳定码。

        未登记的类型当场 KeyError，新增失败种类必须同时决定它的线上身份'''
        for 类型,码 in _失败码表:
            if isinstance(错误,类型):
                return 码
        raise KeyError('没有登记工具边界的团队失败类型：'+type(错误).__name__)
