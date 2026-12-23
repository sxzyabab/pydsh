'详情停在当前时间线页里，身份用树、任务或报告标识'
from __future__ import annotations
__all__=['导航工具']


class 导航工具:
    '详情目标导航对象的构造'
    @staticmethod
    def 任务详情(树标识:str,任务标识:str)->dict:
        '打开一条任务'
        return {'kind':'task','tree':树标识,'task':任务标识}

    @staticmethod
    def 报告详情(报告标识:str)->dict:
        '打开一份报告'
        return {'kind':'report','report':报告标识}
