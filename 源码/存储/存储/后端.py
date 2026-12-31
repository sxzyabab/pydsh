'存储枢纽面向后端的词汇：单元名约束、打开单元时的描述符，以及后端共用的打开表'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from .异常 import 介质格式错误,已关闭错误
__all__=['单元名正则','校验单元描述符','存储后端','键值单元描述符','键值单元','单元快照']

#同时能当文件名和 SQL 标识段。\Z 与 JS 的 $ 不同，不把结尾换行算进匹配
单元名正则=re.compile(r'^[a-z][a-z0-9_]*\Z',re.ASCII)

def 校验单元描述符(描述符:键值单元描述符):
    '单元名和每张表名都必须匹配单元名正则，否则不能安全拼进路径或 SQL'
    if 单元名正则.fullmatch(描述符.名称) is None:
        raise 介质格式错误(f"单元名 '{描述符.名称}' 不符合 {单元名正则.pattern}")
    for 表 in 描述符.表名:
        if 单元名正则.fullmatch(表) is None:
            raise 介质格式错误(f"单元 '{描述符.名称}' 的表名 '{表}' 不符合 {单元名正则.pattern}")

class 存储后端:
    '一份介质上的后端。kv 是键值面，不提供键值能力的后端保持 None；子类在 close 里释放介质'
    def __init__(自身):
        自身._打开的单元={}
        自身._已关=False
        自身.kv=None

    def _占用(自身,描述符:键值单元描述符,已关闭说明:str)->可调用:
        '拒绝已关闭和重复打开，返回单元关闭时摘掉名字的函数。此时还没有登记'
        if 自身._已关:
            raise 已关闭错误(已关闭说明)
        校验单元描述符(描述符)
        if 描述符.名称 in 自身._打开的单元:
            raise 介质格式错误(f"单元 '{描述符.名称}' 已经打开，一个单元只能有一个活句柄")
        名称=描述符.名称
        def 释放():
            自身._打开的单元.pop(名称,None)
        return 释放

    def _登记(自身,名称:str,单元:键值单元)->键值单元:
        自身._打开的单元[名称]=单元
        return 单元

    def close(自身):
        '关掉已打开的单元。重复调用直接返回。子类先调这里，再释放自己的介质'
        if 自身._已关:
            return
        自身._已关=True
        for 单元 in list(自身._打开的单元.values()):
            单元.close()

@数据类
class 键值单元描述符:
    '打开单元时交给后端的静态身份。布局为空是整文件；兼容版本为空表示只接受当前版本'
    名称:str
    版本:int
    表名:list
    有全局:bool
    布局:str=None
    兼容版本:tuple=None

    def 接受版本(自身)->tuple:
        '当前版本，加上声明仍可读的更旧版本'
        兼容=自身.兼容版本 or ()
        return (自身.版本,*兼容)

class 键值单元:
    '三种介质上的单元共用的寿命：描述符、关闭、打开检查。介质差异留在子类'
    可备份记录=False
    def __init__(自身,描述符:键值单元描述符,关闭回调:可调用):
        自身.描述符=描述符
        自身._关闭回调=关闭回调
        自身._已关=False
        自身._不可用=None

    def close(自身):
        '释放单元。重复关闭是空操作，也不清除状态未知错误'
        if 自身._已关:
            return
        自身._已关=True
        自身._关闭回调()

    def _断言打开(自身):
        if 自身._已关:
            raise 已关闭错误(f"单元 '{自身.描述符.名称}' 已关闭")
        if 自身._不可用 is not None:
            raise 自身._不可用

    def 全部读出(自身)->单元快照:
        '只含已声明的表。全局未写或未声明时是 None'
        raise NotImplementedError('键值单元.全部读出')

    def 写记录(自身,表:str,键:str,值:object):
        '覆盖一条记录。表未声明时抛介质格式错误'
        raise NotImplementedError('键值单元.写记录')

    def 删记录(自身,表:str,键列表:list):
        '删掉键列表里的记录。表未声明时抛介质格式错误'
        raise NotImplementedError('键值单元.删记录')

    def 写全局(自身,值:object):
        '写入全局槽。未声明全局槽时抛介质格式错误'
        raise NotImplementedError('键值单元.写全局')

@数据类
class 单元快照:
    '一次全部读出的结果。表是表名到记录映射，全局值从未写入时是 None'
    记录映射:dict
    全局值:object=None
