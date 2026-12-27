'定位 LibreOffice Kit。本进程使用内建纯 Python 转换器，始终可用'
from __future__ import annotations
from dataclasses import dataclass as 数据类
__all__=['解析套件模块','套件定位']

@数据类(frozen=True)
class 套件定位:
    '一次 Kit 查找的结果。内建转换器只有可用一种结果'
    种类:str
    错误:object=None

def 解析套件模块()->套件定位:
    '内建纯 Python 转换器随进程提供，不依赖外部安装'
    return 套件定位('可用',None)
