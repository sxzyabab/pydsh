'''计划域的纯类型：plan 投影键声明的唯一归属处。进程内传计划投影对象，线路键只出现在从原始与转字典。'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from .异常 import 计划模式错误

__all__=['计划投影']

@数据类(frozen=True)
class 计划投影:
    '计划投影的线上值：已记录模式，以及是否有未决选择'
    激活:bool
    未决:bool

    @classmethod
    def 从原始(类,数据:object)->计划投影:
        '从投影字典读出'
        if type(数据) is not dict:
            raise 计划模式错误('计划投影必须是对象')
        if 'active' not in 数据 or 'pending' not in 数据:
            raise 计划模式错误('计划投影需要 active 与 pending')
        return 类(数据['active'],数据['pending'])

    def 转字典(自身)->dict:
        '写成投影字典'
        return {'active':自身.激活,'pending':自身.未决}
