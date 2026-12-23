'定位 LibreOffice Kit。本进程没有 Node 的 Kit 包，查找结果是缺失'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from .异常 import 套件错误
__all__=['解析套件模块','套件定位']

@数据类(frozen=True)
class 套件定位:
    '一次 Kit 查找的结果。本进程只有缺失这一种'
    种类:str
    错误:套件错误

def 解析套件模块()->套件定位:
    '没有可导入的 Kit 入口。下一次调用会再查，不把这次缺失缓存成永久失败'
    return 套件定位('缺失',套件错误('未安装 LibreOffice Kit。'))
