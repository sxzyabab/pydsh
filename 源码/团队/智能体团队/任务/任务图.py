'任务依赖图校验'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..异常 import 团队参数非法
if 仅类型检查:
    from .任务 import 团队任务

__all__=['任务图工具']


class 任务图工具:
    '任务依赖图校验'

    @staticmethod
    def 断言任务图候选(当前:list,候选:团队任务):
        '''在替换一条候选快照后校验完整活动任务图。

        每条活动任务既要指向存在的、未删除的 blocker，又要在整图上无环'''
        任务表={}
        for 任务 in 当前:
            任务表[任务.标识]=任务
        任务表[候选.标识]=候选
        活动=[]
        for 任务 in 任务表.values():
            if not 任务.是删除():
                活动.append(任务)
        for 任务 in 活动:
            见过的阻塞=set()
            for 阻塞标识 in 任务.阻塞:
                if 阻塞标识==任务.标识:
                    raise 团队参数非法(f'团队任务 {任务.标识!r} 不能阻塞自己')
                if 阻塞标识 in 见过的阻塞:
                    raise 团队参数非法(f'团队任务 {任务.标识!r} 重复了阻塞 {阻塞标识!r}')
                阻塞=任务表[阻塞标识] if 阻塞标识 in 任务表 else None
                if 阻塞 is None or 阻塞.是删除():
                    raise 团队参数非法(
                        f'{任务.标识!r} 的阻塞任务 {阻塞标识!r} 不存在或已删除')
                见过的阻塞.add(阻塞标识)
        _断言无环(活动)


def _断言无环(活动:list):
    '深度优先找环。只有活动任务参与，已删除的边不算'
    任务表={}
    for 任务 in 活动:
        任务表[任务.标识]=任务
    访问中=set()
    访问过=set()

    def 访问(标识:str):
        '从一个任务出发走它的阻塞边'
        if 标识 in 访问中:
            raise 团队参数非法(f'任务依赖成环，环上有 {标识!r}')
        if 标识 in 访问过:
            return
        任务=任务表[标识] if 标识 in 任务表 else None
        if 任务 is None:
            return
        访问中.add(标识)
        for 阻塞标识 in 任务.阻塞:
            访问(阻塞标识)
        访问中.discard(标识)
        访问过.add(标识)

    for 任务 in 活动:
        访问(任务.标识)
