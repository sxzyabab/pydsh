'命令行应用读写的进程流，放在包入口之外，测试替换不扩大公开面'
from __future__ import annotations
lazy import sys
lazy from dataclasses import dataclass as 数据类
__all__=['内部流']


@数据类(eq=False)
class 进程流:
    '标准流与读入。测试改字段，不把替换口放进包入口'
    标准输入是否终端:object
    标准输出:object
    标准错误:object
    读取标准输入:object

def 标准输入是否终端()->bool:
    '标准输入是否接到终端'
    探测=getattr(sys.stdin,'isatty',None)#不是所有流都有 isatty
    if not callable(探测):
        return False
    return bool(探测())

def 读取标准输入()->str:
    '阻塞读完标准输入，收成 UTF-8 文本'
    return sys.stdin.read()

内部流=进程流(标准输入是否终端,sys.stdout,sys.stderr,读取标准输入)
