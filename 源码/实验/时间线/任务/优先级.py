'任务图的一次原子修改、历史和加权进度。输入列表不会被改写'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ..记录.校验任务 import 时间线任务
__all__=['任务优先级工具']


class 任务优先级工具:
    '用户优先级沿子树向下继承与下一项工作短名单'
    @staticmethod
    def 有效优先级(任务表:list)->dict:
        '用户优先级沿子树向下。子任务自己写了就盖过父级'
        按标识={任务.标识:任务 for 任务 in 任务表}
        结果={}

        def 访问(任务:时间线任务)->object:
            '沿父链取最近的显式优先级'
            if 任务.标识 in 结果:
                return 结果[任务.标识]
            父=None if 任务.父级 is None else 按标识.get(任务.父级)
            if 任务.优先级 is not None:
                优先级=任务.优先级
            elif 父 is None:
                优先级=None
            else:
                优先级=访问(父)
            结果[任务.标识]=优先级
            return 优先级

        for 任务 in 任务表:
            访问(任务)
        return 结果

    @staticmethod
    def 优先任务(树表:list,上限:int=12)->list:
        '下一项工作只留短名单。完成的和故意不可用的不进队列'
        候选=[]
        for 树 in 树表:
            优先级=任务优先级工具.有效优先级(树['tasks'])
            父级=set()
            for 任务 in 树['tasks']:
                if 任务.状态!='retired':
                    父级.add(任务.父级)
            for 任务 in 树['tasks']:
                if 任务.标识 in 父级:
                    continue
                if 任务.状态!='active' and 任务.状态!='pending':
                    continue
                这一项=优先级.get(任务.标识)
                if 这一项 is None:
                    continue
                候选.append({
                    'tree':树['id'],
                    'task':任务.标识,
                    'title':任务.标题,
                    'priority':这一项,
                    'status':任务.状态,
                })
        候选.sort(key=任务优先级工具.优先级键)
        return 候选[:上限]

    @staticmethod
    def 优先级键(项:dict)->str:
        'P0 排在 P3 前面'
        return 项['priority']
