'任务视图的纯派生：就绪性与写范围重叠警告。任务板与投影共用同一份判据'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .任务 import 团队任务视图
if 仅类型检查:
    from .任务 import 团队任务

__all__=['任务视图工具']


class 任务视图工具:
    '任务视图的纯派生：就绪性与写范围重叠警告'

    @staticmethod
    def 任务就绪(状态:dict,任务:团队任务)->bool:
        '当前全部 blocker 是否已完成'
        for 标识 in 任务.阻塞:
            命中=None
            for 候选 in 状态['tasks']:
                if 候选.标识==标识:
                    命中=候选
                    break
            if 命中 is None or 命中.状态!='completed':
                return False
        return True

    @staticmethod
    def 投影任务视图(状态:dict,任务:团队任务)->团队任务视图:
        '''带 owner 名、就绪性与写入范围重叠警告的任务视图。

        提交方可在追加前传入自己的前置状态：任务的阻塞关系与其他任务写范围不会因这次追加而变'''
        #进行中的其它任务，写范围相同或互为前缀就算重叠
        警告=set()
        for 其它 in 状态['tasks']:
            if 其它.标识==任务.标识 or 其它.状态!='in_progress':
                continue
            重叠=False
            for 左 in 任务.写范围:
                for 右 in 其它.写范围:
                    if 左==右 or 左.startswith(右+'/') or 右.startswith(左+'/'):
                        重叠=True
                        break
                if 重叠:
                    break
            if 重叠:
                警告.add(f'write scopes overlap with {其它.标识}')
        return 团队任务视图(
            任务.标识,任务.修订,任务.标题,任务.详情,任务.状态,
            任务.状态=='pending' and 任务视图工具.任务就绪(状态,任务),
            任务.阻塞,任务.写范围,
            tuple(sorted(警告)),
            任务.所有者标识,任务.所有者名,
        )
