'''回复智能体的候选名单：预设名册与模型名录
名单读得到就交给下拉，读不到就交 None，让对话框退回文字框；这是上游写明的行为
'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from .异常 import 即时通讯绑定界面错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '预设选项','模型选项','提供方选项','候选名单','工作区选项','选择工具',
]


@数据类(frozen=True)
class 预设选项:
    '一个可用的智能体预设'
    标识:str
    名称:str


@数据类(frozen=True)
class 模型选项:
    '一个服务商下面可选的模型'
    标识:str
    名称:str


@数据类(frozen=True)
class 提供方选项:
    '一个服务商与它下面的模型列'
    标识:str
    名称:str
    模型列:tuple


@数据类(frozen=True)
class 候选名单:
    '回复智能体的预设与提供方名单。某一边的服务不在就是 None'
    预设:tuple|None=None
    提供方:tuple|None=None

    def 找模型列(自身,提供方标识:str)->tuple|None:
        '这个服务商下面的模型。服务商不在名单里时返回 None，界面退回文字框'
        if 自身.提供方 is None:
            return None
        for 提供方 in 自身.提供方:
            if 提供方.标识==提供方标识:
                return 提供方.模型列
        return None


@数据类(frozen=True)
class 工作区选项:
    '工作目录挑选里的一个已知工作区'
    路径:str
    标题:str


class 选择工具:
    '从上下文服务读取候选名单与工作区，并把外部字典收成只读值'

    @staticmethod
    def 读选择(上下文:上下文)->候选名单:
        '预设名册与服务商模型名录。某个服务不在就那一边给 None'
        预设=上下文.获取服务('agentPresets',False)
        语言模型=上下文.获取服务('llm',False)
        return 候选名单(
            预设=None if 预设 is None else 选择工具.读预设(预设),
            提供方=None if 语言模型 is None else 选择工具.读提供方(语言模型))

    @staticmethod
    def 读预设(预设:object)->tuple:
        '可以用的预设，坏掉的不列。每项是 标识 与 名字'
        结果=预设.远程列出()
        行列=[]
        for 行 in 结果.预设:
            if 行.损坏说明 is not None:
                continue
            标识=行.标识
            if not isinstance(标识,str):
                raise 即时通讯绑定界面错误('预设名册的预设缺少文本标识')
            名称=行.名称
            if 名称 is None or 名称=='':
                名称=标识
            elif not isinstance(名称,str):
                raise 即时通讯绑定界面错误('预设名册的预设名称必须是文本')
            行列.append(预设选项(标识,名称))
        return tuple(行列)

    @staticmethod
    def 读提供方(语言模型:object)->tuple:
        '服务商与它下面的模型。每项是 标识、名字、模型列'
        提供方列=[]
        for 提供方 in 语言模型.列出提供方():
            if not isinstance(提供方,dict):
                raise 即时通讯绑定界面错误('服务商名录的每一项必须是对象')
            提供方标识=提供方.get('id')
            提供方名称=提供方.get('name')
            if not isinstance(提供方标识,str) or not isinstance(提供方名称,str):
                raise 即时通讯绑定界面错误('服务商名录的每一项需要文本标识与名称')
            模型列=[]
            for 模型 in 语言模型.列出模型(提供方标识):
                模型标识=模型.标识
                模型名称=模型.名称
                if not isinstance(模型标识,str) or not isinstance(模型名称,str):
                    raise 即时通讯绑定界面错误('模型名录的每一项需要文本标识与名称')
                模型列.append(模型选项(模型标识,模型名称))
            提供方列.append(提供方选项(提供方标识,提供方名称,tuple(模型列)))
        return tuple(提供方列)

    @staticmethod
    def 读工作区(上下文:上下文)->tuple:
        '已知工作区，给工作目录挑选用。每项是 路径 与 标题'
        注册表=上下文.获取服务('workspaceRegistry',False)
        if 注册表 is None:
            return ()
        条目列=[]
        for 工作区 in 注册表.列出():
            路径=工作区.路径
            标题=工作区.标题
            if not isinstance(路径,str) or not isinstance(标题,str):
                raise 即时通讯绑定界面错误('工作区的路径与标题必须是文本')
            条目列.append(工作区选项(路径,标题))
        return tuple(条目列)
