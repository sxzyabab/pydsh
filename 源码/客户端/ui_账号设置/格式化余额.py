'按平台网页的两位小数和不足一分规则显示余额'
from __future__ import annotations
lazy from decimal import Decimal,ROUND_DOWN,ROUND_HALF_UP

__all__=['余额格式工具']

class 余额格式工具:
    '余额数字的分组与展示'

    @staticmethod
    def 加逗号(文本:str)->str:
        '整数部分按三位分组'
        段=文本.split('.')
        return format(int(段[0]),',')+'.'+段[1]

    @staticmethod
    def 格式化余额(金额:object,符号:str)->str:
        '带符号的余额。零是 0.00，不足一分按小于或最小一分显示'
        值=Decimal(金额)
        分=Decimal('0.01')
        if 值==0:
            return 符号+'0.00'
        if 值<0:
            if 值>Decimal('-0.01'):
                尾='0.01'
            else:
                正=abs(值).quantize(分,rounding=ROUND_HALF_UP)
                尾=余额格式工具.加逗号(format(正,'f'))
            return '-'+符号+尾
        if 值<分:
            return '<'+符号+'0.01'
        舍=值.quantize(分,rounding=ROUND_DOWN)
        return 符号+余额格式工具.加逗号(format(舍,'f'))
