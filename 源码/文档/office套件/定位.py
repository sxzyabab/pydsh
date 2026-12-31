'定位 LibreOffice Kit。本进程使用内建纯 Python 转换器，始终可用'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
__all__=['套件定位']

@数据类(frozen=True)
class 套件定位:
    '一次 Kit 查找的结果。内建转换器只有可用一种结果'
    种类:str
    错误:object=None
