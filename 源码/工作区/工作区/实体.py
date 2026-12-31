'包私有工作区实体，以及界面读工作区列表要的投影与事实名'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import os
lazy from dataclasses import dataclass as 数据类
lazy from datetime import datetime
lazy from zoneinfo import ZoneInfo
lazy from .异常 import 工作区错误,工作区移动无效错误
lazy from .规格 import 工作区记录

__all__=['工作区实体','工作区行','工作区列表','工作区列表变了']

工作区列表变了='workspaces/changed'#注册表变了就广播，界面按事实名订阅后重读


@数据类(frozen=True)
class 工作区行:
    '界面看见的一份工作区。path 是默认环境的主目录'
    标识:str
    路径:str
    标题:str
    会话标识:tuple
    创建时刻:str
    最近变更:str

    def 转字典(自身)->dict:
        '写成界面旧字段。只给仍按线路键读的出口用'
        return {
            'workspaceId':自身.标识,
            'path':自身.路径,
            'title':自身.标题,
            'sessionIds':list(自身.会话标识),
            'createdAt':自身.创建时刻,
            'updatedAt':自身.最近变更,
        }


@数据类(frozen=True)
class 工作区列表:
    '界面的工作区列表视图'
    条目:tuple
    归档会话标识:tuple
    钉住会话标识:tuple
    阶段:str='ready'

    def 转字典(自身)->dict:
        '写成界面旧字段。只给仍按线路键读的出口用'
        return {
            'items':[一项.转字典() for 一项 in 自身.条目],
            'archivedSessionIds':list(自身.归档会话标识),
            'pinnedSessionIds':list(自身.钉住会话标识),
            'phase':自身.阶段,
        }


class 工作区实体:
    '一份工作区。只由注册表构造，写操作回到注册表'
    def __init__(自身,注册表:object,标识:str,记录:工作区记录):
        '记下注册表、稳定标识和当前存储记录'
        自身.注册表=注册表
        自身.标识=标识
        自身.记录=记录

    @property
    def 默认环境标识(自身)->str:
        '它拥有的环境。新会话从这里起始'
        return 自身.记录.默认环境标识

    @property
    def 路径(自身)->str:
        '默认环境的主目录。界面与旧出口仍按 path 读它'
        return 自身.注册表.环境主目录(自身.记录.默认环境标识)

    @property
    def 标题(自身)->str:
        '展示标题'
        return 自身.记录.标题

    @property
    def 创建时刻(自身)->str:
        return 自身.记录.创建时刻

    @property
    def 最近变更(自身)->str:
        return 自身.记录.最近变更

    @property
    def 会话标识列(自身)->list:
        '账本里的会话。归属只看账本，不再比对目录'
        return list(自身.记录.会话标识)

    def 设标题(自身,标题:str)->工作区实体:
        def 换标题(记录:工作区记录)->工作区记录:
            return 记录.换(标题=标题)
        return 自身.变更(换标题)

    def 挂接会话(自身,会话号:object)->工作区实体:
        '挂接会话。归属只看账本，任何已存在的会话都能加入'
        if 自身.注册表.会话归属(会话号) not in (None,自身.标识):
            raise 工作区错误('无法挂接会话：它已被另一个工作区记账')
        def 前置入账(记录:工作区记录)->工作区记录:
            if 会话号 in 记录.会话标识:
                return 记录
            return 记录.换(会话标识=(会话号,)+记录.会话标识)
        return 自身.变更(前置入账)

    def 按锚重排会话(自身,会话号:object,锚会话号:object=None)->工作区实体:
        '按锚重排会话账本'
        def 重排(记录:工作区记录)->工作区记录:
            if 会话号 not in 记录.会话标识:
                raise 工作区移动无效错误('会话未入账，无法移动')
            if 锚会话号 is not None and 锚会话号 not in 记录.会话标识:
                raise 工作区移动无效错误('锚会话未入账，无法移动')
            if 锚会话号==会话号:
                return 记录
            去掉=[会话项 for 会话项 in 记录.会话标识 if 会话项!=会话号]
            位置=len(去掉) if 锚会话号 is None else 去掉.index(锚会话号)
            新顺序=tuple(去掉[:位置]+[会话号]+去掉[位置:])
            if 新顺序==记录.会话标识:
                return 记录
            return 记录.换(会话标识=新顺序)
        return 自身.变更(重排)

    def 卸下会话(自身,会话号:object)->工作区实体:
        '卸下会话。本来就不在账上则不动'
        def 卸下(记录:工作区记录)->工作区记录:
            if 会话号 not in 记录.会话标识:
                return 记录
            return 记录.换(会话标识=tuple(会话项 for 会话项 in 记录.会话标识 if 会话项!=会话号))
        return 自身.变更(卸下)

    def 变更(自身,函数:可调用)->工作区实体:
        '唯一写路径。没有变化时交回同一份记录，表据此不写盘'
        def 更新(当前字典:dict)->dict:
            当前=工作区记录.从原始(当前字典)
            改后记录=函数(当前)
            if 改后记录 is 当前:
                return 当前字典
            return 改后记录.换(
                最近变更=datetime.now(ZoneInfo('UTC')).isoformat(),
            ).转字典()
        下一=自身.注册表.工作区表().更新(自身.标识,更新)
        自身.记录=工作区记录.从原始(下一)
        自身.注册表.通知列表()


class 工作区列表工具:
    '界面的工作区列表视图'

    @staticmethod
    def 投影工作区列表(注册表:object)->工作区列表:
        '界面的工作区列表视图。读发生在渲染提交时，注册表自己就是权威'
        条目=[]
        for 实体 in 注册表.列出():
            条目.append(工作区行(
                实体.标识,实体.路径,实体.标题,tuple(实体.会话标识列),
                实体.创建时刻,实体.最近变更,
            ))
        return 工作区列表(
            tuple(条目),
            tuple(注册表.归档会话标识列),
            tuple(注册表.钉住会话标识列),
        )
