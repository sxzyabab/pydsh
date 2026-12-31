'''定时表达式和重复规则共用的到期结果与决策下界。'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

lazy from .异常 import 发生计算错误,瞬间格式错误
lazy from .瞬间 import 瞬间工具


@数据类(frozen=True)
class 到期发生:
    '最近一次到期的 UTC 瞬间，以及严格晚于决策时刻的下一次'
    发生时刻:str
    下次时刻:str|None=None


class 到期决策工具:
    '把已提交的计划于与接受于收成可以比较的发生下界'
    @staticmethod
    def 解析重复决策(计划于文本:object,接受于毫秒:object)->int:
        '校验已提交的计划于和接受于。接受于不得早于计划于，返回计划于毫秒'
        if not isinstance(计划于文本,str):
            raise 发生计算错误('计划于必须是规范四位年瞬间')
        try:
            计划于=瞬间工具.解析四位年瞬间(计划于文本)
        except 瞬间格式错误 as 错误:
            raise 发生计算错误('计划于必须是规范四位年瞬间') from 错误
        if not 瞬间工具.是否四位年瞬间(接受于毫秒) or 接受于毫秒<计划于:
            raise 发生计算错误('接受于必须在四位年范围内且不早于计划于')
        return 计划于
