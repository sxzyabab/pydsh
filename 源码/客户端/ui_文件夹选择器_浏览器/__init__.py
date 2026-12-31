'页内目录对话框插件。浏览流登记进主屏与侧栏两个目录流空洞'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import (
    异常,
    流,
    目录列举,
    目录绘制,
    目录交互,
    目录浏览器组件,
    样式_目录浏览器,
)
lazy from .流 import 浏览目录流
lazy from .目录浏览器组件 import 目录浏览器
lazy from .样式_目录浏览器 import 所有样式,样式模块
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...宿主.目录选择器 import 目录列表

__all__=[
    '异常','流','目录列举','目录绘制','目录交互','目录浏览器组件','样式_目录浏览器',
    '浏览目录流','目录浏览器','所有样式','样式模块',
    '文件夹选择器浏览器插件',
]


class 文件夹选择器浏览器插件:
    '把浏览流登记进两个目录流空洞'
    依赖=['slots','uiWorkspace']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        def 注入面(*位置参数:object)->dict:
            '列举与创建'
            def 列举目录(路径:str|None=None,信号:object=None)->目录列表:
                '转调工作区界面的列举'
                return 上下文.uiWorkspace.listDirectory(路径,信号)#列举
            def 创建目录(路径:str,名:str)->str:
                '转调工作区界面的创建'
                return 上下文.uiWorkspace.createDirectory(路径,名)#创建
            return {#注入
                'listDirectory':列举目录,#列举
                'createDirectory':创建目录,#创建
            }#注入结束
        def 两侧登记():
            '两个洞各登记同一个组件类，渲染器按页各造一份，节点不跨页'
            yield 上下文.slots.register({#主屏洞
                'name':'conversation.hero.workspace.directoryFlow',#槽位名
                'inject':注入面,#注入
            },浏览目录流)#占用组件
            yield 上下文.slots.register({#侧栏洞
                'name':'sidebar.workspaces.directoryFlow',#槽位名
                'inject':注入面,#注入
            },浏览目录流)#占用组件
        def 挂侧栏()->object:
            '等侧栏洞出现后再把两侧登记做进同一笔'
            return 上下文.slots.inject('sidebar.workspaces.directoryFlow',两侧登记)#侧栏
        上下文.slots.inject('conversation.hero.workspace.directoryFlow',挂侧栏)#主屏包住侧栏

default=文件夹选择器浏览器插件
