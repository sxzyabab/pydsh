'''索引对账时用的观察结果。先列两次语料，两次一致才把这一瞬交给索引
'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类,replace

__all__=['持久化绑定','会话观察','持久快照','稳定观察','目标观察','活替换批次']


@数据类(frozen=True)
class 持久化绑定:
    '这一绑定对象就是身份。服务换掉后不能复用已缓存修订'
    身份:object
    服务:object

    def 有效(自身)->bool:
        '这一时刻到底有没有持久化服务'
        return 自身.服务 is not None


@数据类(frozen=True)
class 会话观察:
    '对一条会话的完整观察：脱离的会话头、继承切点、搜索文档与指纹'
    会话头:dict
    继承事件数:int
    搜索文档:list
    指纹:str


@数据类(frozen=True)
class 持久快照:
    '持久化服务列出的一条会话：只有头与修订，读过事件后才填 已载'
    会话头:dict
    修订:str
    已载:会话观察=None

    def 带上(自身,观察:会话观察)->持久快照:
        '附上已经读出来的观察结果'
        return replace(自身,已载=观察)


@数据类(frozen=True)
class 稳定观察:
    '一次稳定下来的语料观察：绑定、持久会话映射与活会话映射'
    持久化绑定:持久化绑定
    持久会话映射:dict
    活会话映射:dict


@数据类(frozen=True)
class 目标观察:
    '被检索的那一个会话：脱离的头，以及它当前的语料世代标识'
    会话头:dict
    世代标识:str


@数据类(frozen=True)
class 活替换批次:
    '一次活会话索引替换的三个入参'
    条目:会话观察
    世代:int
    已持久:bool
