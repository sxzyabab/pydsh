'''导入适配器共用的东西：一台工具读到的服务器，以及单条目的字段读取。

适配器交回的都是普通字典，键固定为 name、project、disabled、transport、
command、args、cwd、url、blocked 里该有的那几项；blocked 自己带 kind 与 detail。'''
from __future__ import annotations
from collections.abc import Callable as 可调用
import os

__all__=[
    '是表','字段读取','条目阻断','受阻服务器','文件在',
]


def 是表(值:object)->bool:
    '解析出来的值是不是一张表。数组与标量都不是'
    return isinstance(值,dict)


def 文件在(变量目录:object,回退目录:str,文件名:str)->str:
    '一台工具的配置文件的绝对路径。变量给了目录就用它，空串与未设一样'
    if 变量目录 is None or 变量目录.strip()=='':
        目录=回退目录
    else:
        目录=变量目录
    return os.path.abspath(os.path.join(目录,文件名))


def _是文本(值:object)->bool:
    '是不是字符串'
    return isinstance(值,str)


def _是文本列表(值:object)->bool:
    '是不是一串字符串'
    if not isinstance(值,list):
        return False
    for 项 in 值:
        if not isinstance(项,str):
            return False
    return True


def _是开关(值:object)->bool:
    '是不是布尔'
    return isinstance(值,bool)


class 字段读取:
    '读一条配置里的字段。类型不符的字段记下第一个，值当缺席'
    def __init__(自身,表:dict):
        '只记这一条配置'
        自身._表=表
        自身._首个=None

    @property
    def 不符(自身)->str|None:
        '读到现在的第一个类型不符的字段'
        return 自身._首个

    def 文本(自身,键:str)->str|None:
        '读一个字符串字段。缺席是 None'
        return 自身._读(键,_是文本)

    def 列表(自身,键:str)->list:
        '读一个字符串列表字段。缺席是空表'
        结果=自身._读(键,_是文本列表)
        if 结果 is None:
            return []
        return 结果

    def 开关(自身,键:str)->bool|None:
        '读一个布尔字段。缺席是 None'
        return 自身._读(键,_是开关)

    def _读(自身,键:str,判定:可调用)->object:
        '读一次。类型不符记下字段名并交回 None'
        值=自身._表[键] if 键 in 自身._表 else None
        if 值 is None or 判定(值):
            return 值
        if 自身._首个 is None:
            自身._首个=键
        return None


def 条目阻断(字段:object)->dict|None:
    '一个字段读不出来时的阻断原因。没有字段就没有阻断'
    if 字段 is None:
        return None
    return {'kind':'entry','detail':字段}


def 受阻服务器(名称:str,项目:object,阻断:dict)->dict:
    '一台既没有命令也没有网址的服务器。它进不了导入，但要在列表里说清原因'
    return {'name':名称,'project':项目,'disabled':False,'blocked':阻断}
