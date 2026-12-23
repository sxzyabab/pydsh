'同一查询与同一文件的关联只问一次宿主，多个按钮共用一份结果。'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类,field as 字段
from weakref import WeakKeyDictionary as 弱键字典
from .打开目标按钮 import 打开应用
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['文件关联','关联结果状态','关联结果存储','关联读者','关联租约','读文件应用列']


@数据类(frozen=True)
class 文件关联:
    '''一份系统关联查询的结果。
    加载中为真时应用列是空的；失败为真时应用列也是空的。
    两个标志不会同时为真。'''
    应用列:tuple=()
    加载中:bool=True
    失败:bool=False


@数据类
class 关联结果状态:
    '一份共享关联的当前结果'
    结果:文件关联=字段(default_factory=文件关联)


class 关联结果存储:
    '一份共享关联的唯一所有者。变化用 context 广播'
    事件名='open-in-app/associations/changed'

    def __init__(自身,上下文:上下文):
        '结果从加载中开始'
        自身.上下文=上下文
        自身.状态=关联结果状态()

    def 读快照(自身)->文件关联:
        '当前结果。两次变化之间是同一个对象'
        return 自身.状态.结果

    def 订(自身,监听:可调用)->可调用:
        '把广播转成无参回调，交回退订'
        def 变化(*_忽略:object):
            监听()
        return 自身.上下文.监听(自身.事件名,变化)

    def 变了(自身):
        '一次写入广播一次'
        自身.上下文.广播(自身.事件名)

    def 设(自身,结果:文件关联):
        '换一份结果'
        自身.状态.结果=结果
        自身.变了()


def 读文件应用列(原始:object)->tuple:
    '''宿主给的文件关联列表。
    不是 list 或 tuple 时抛 TypeError；每一项不是 dict 时也抛 TypeError。
    id 必需，缺失抛 KeyError，值转成字符串。
    name 缺席或为 None 时为空串；icon 缺席或为 None 时没有图标。
    default 只有 True 才算默认。'''
    if type(原始) not in (list,tuple):
        raise TypeError('文件关联必须是 list 或 tuple')
    列=[]
    for 项 in 原始:
        if type(项) is not dict:
            raise TypeError('每一条文件关联必须是 dict')
        名称=''
        if 项.get('name') is not None:
            名称=str(项['name'])
        图标=项.get('icon')
        if 图标 is not None:
            图标=str(图标)
        默认=项.get('default') is True
        列.append(打开应用(
            标识=str(项['id']),
            名称=名称,
            图标=图标,
            默认=默认,
        ))
    return tuple(列)


class 关联读者:
    '一份共享关联：结果存储、租客数与刷新'
    def __init__(自身,目标:object,查询:可调用,上下文:上下文):
        '记下目标与查询，结果从加载中开始'
        自身.目标=目标
        自身.查询=查询
        自身.结果=关联结果存储(上下文)
        自身.租客数=0

    def 刷新(自身):
        '再查这个文件。查询返回 None 表示失败，与空列表分开'
        原始=自身.查询(自身.目标,None)
        if 原始 is None:
            自身.结果.设(文件关联(加载中=False,失败=True))
            return
        自身.结果.设(文件关联(
            应用列=读文件应用列(原始),
            加载中=False,
        ))


读者表=弱键字典()


class 关联租约:
    '一个组件对共享关联的租期。最后一个租客离开时丢掉这份结果'
    def __init__(自身,目标:object,查询:可调用,监听:可调用,上下文:上下文):
        '挂上共享关联，结果每次变化都通知监听'
        自身.目标=目标
        自身.查询=查询
        自身.监听=监听
        自身.上下文=上下文
        自身.读者=None
        自身.退订=None
        自身.进入()

    def 进入(自身):
        '取或建这一份读者，登记租客并订阅结果'
        目标表=读者表.get(自身.查询)
        if 目标表 is None:
            目标表={}
            读者表[自身.查询]=目标表
        初次=False
        读者=目标表.get(自身.目标)
        if 读者 is None:
            读者=关联读者(自身.目标,自身.查询,自身.上下文)
            目标表[自身.目标]=读者
            初次=True
        读者.租客数=读者.租客数+1
        自身.读者=读者
        if 初次:
            读者.刷新()#先读一次再订阅：初读的同步通知会落进正在提交的业主里，造成重入
        自身.退订=读者.结果.订(自身.监听)

    def 快照(自身)->文件关联:
        '当前结果'
        return 自身.读者.结果.读快照()

    def 刷新(自身):
        '再查一次。没有租约时什么都不做'
        if 自身.读者 is not None:
            自身.读者.刷新()

    def 拆除(自身):
        '退订并减少租客。最后一个离开时丢掉这份读者。重复调用是空操作'
        读者=自身.读者
        if 读者 is None:
            return
        自身.读者=None
        if 自身.退订 is not None:
            自身.退订()
            自身.退订=None
        读者.租客数=读者.租客数-1
        if 读者.租客数>0:
            return
        目标表=读者表.get(自身.查询)
        if 目标表 is None:
            return
        if 自身.目标 in 目标表:
            del 目标表[自身.目标]
        if len(目标表)==0:
            del 读者表[自身.查询]
