'计划、阅读和回复讨论。用户自己的编辑不从这些工具进去'
from __future__ import annotations

__all__=['拉取工具']


class 拉取工具:
    '关闭目标前查看剩余工作。暂停的叶子只计数，不建议'

    @staticmethod
    def 拉取顺序(任务:dict)->tuple:
        '优先级在前，同优先级时进行中的靠前'
        优先级=任务['effectivePriority'] or 'P4'
        进行=0 if 任务['status']=='active' else 1
        return (优先级,进行)

    @staticmethod
    def 拉取行(任务:dict)->dict:
        '建议列表只留模型下一步要用的字段'
        return {
            'id':任务['id'],
            'parent':任务['parent'],
            'title':任务['title'],
            'status':任务['status'],
            'done':任务['done'],
            'note':任务['note'],
            'priority':任务['effectivePriority'],
        }
