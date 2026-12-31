'''文件内查找：区分大小写、整词、正则三个开关与匹配计数。

最多统计一万项，超出显示为已截断。'''
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类

__all__=['查找选项','查找状态','查找工具','匹配上限']

匹配上限=10000#超过这个数就只报已截断


@数据类(frozen=True)
class 查找选项:
    '一次查找的三个开关'
    区分大小写:bool=False
    整词:bool=False
    正则:bool=False


@数据类(frozen=True)
class 查找状态:
    '一次查找的结果'
    总数:int
    已截断:bool
    位置:tuple

    @classmethod
    def 空(类)->查找状态:
        '没有查询时的状态'
        return 类(0,False,())


class 查找工具:
    '在完整源码上算匹配位置'

    @staticmethod
    def 计算匹配(源码:str,查询:str,选项:查找选项=None)->查找状态:
        '''在完整源码上算匹配位置。

        零长度匹配会被跳过，避免正则空匹配导致无限计数。'''
        if 查询=='':
            return 查找状态.空()
        开关=选项 if 选项 is not None else 查找选项()
        模式=查询 if 开关.正则 else re.escape(查询)
        if 开关.整词:
            模式=r'\b'+模式+r'\b'
        旗标=0 if 开关.区分大小写 else re.IGNORECASE
        try:
            正则=re.compile(模式,旗标)
        except re.error:
            return 查找状态.空()#非法正则当没有匹配，由界面提示
        位置=[]
        已截断=False
        for 匹配 in 正则.finditer(源码):
            if 匹配.start()==匹配.end():
                continue#跳过零长度匹配
            if len(位置)>=匹配上限:
                已截断=True
                break
            位置.append((匹配.start(),匹配.end()))
        return 查找状态(len(位置),已截断,tuple(位置))
