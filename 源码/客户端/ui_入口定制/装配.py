'把同一组菜单行登记进三个区域的更多菜单'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import 入口菜单内容
lazy from .入口菜单内容 import 入口菜单内容 as 入口菜单内容类,导航在场变了
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['入口菜单内容','入口定制界面插件']

创造提示=frozendict({
    'sidebar':'创建一个带左侧栏入口的 DSH 插件。',
    'conversation':'创建一个 DSH 会话视图插件。',
    'rightbar':'创建一个带右侧栏入口的 DSH 插件。',
})


class 入口定制界面插件:
    '把同一组菜单行登记进三个区域的更多菜单'
    依赖=['slots','uiWorkspace']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        在场={'值':False}#导航服务是否在场，变化由广播告知
        def 设在场(值:object):
            '换一份在场标记并广播'
            在场['值']=值 is True
            上下文.广播(导航在场变了)
        def 跟随导航(作用域:上下文):
            '插件页提供导航时才显示浏览一行'
            def 登记()->可调用:
                '在场时为真，卸下时为假'
                设在场(True)
                def 离开():
                    '导航服务离开'
                    设在场(False)
                return 离开
            作用域.副作用(登记,'entry-customization: plugin navigation presence')
        上下文.inject(['pluginNavigation'],跟随导航)
        def 注入(区域:str,*位置参数:object)->dict:
            '这一区域的身份和两个动作'
            def 浏览插件():
                '打开插件页主列表'
                导航=上下文.get('pluginNavigation')
                if 导航 is not None:
                    导航.openList()
            def 创造插件():
                '用这一区域的中文提示准备草稿，不发送'
                上下文.uiWorkspace.startSession(None,{
                    'agentPreset':'cordis',
                    'prompt':创造提示[区域],
                    'whenDraftExists':'append',
                })
            return {
                'region':区域,
                '导航在场':在场,
                'browsePlugins':浏览插件,
                'createPlugin':创造插件,
            }
        def 注入侧栏()->dict:
            '侧栏区域'
            return 注入('sidebar')
        def 挂侧栏()->object:
            '左侧栏更多菜单'
            return 上下文.slots.register({
                'name':'sidebar.panellist.actions',
                'id':'entry-customization',
                'inject':注入侧栏,
            },入口菜单内容类)
        def 注入会话()->dict:
            '会话区域'
            return 注入('conversation')
        def 挂会话()->object:
            '会话视图更多菜单'
            return 上下文.slots.register({
                'name':'conversation.session.header.views.actions',
                'id':'entry-customization',
                'inject':注入会话,
            },入口菜单内容类)
        def 注入右栏()->dict:
            '右栏区域'
            return 注入('rightbar')
        def 挂右栏()->object:
            '右栏起始页更多菜单'
            return 上下文.slots.register({
                'name':'sidebar.right.tab.guide.actions',
                'id':'entry-customization',
                'inject':注入右栏,
            },入口菜单内容类)
        上下文.slots.inject('sidebar.panellist.actions',挂侧栏)
        上下文.slots.inject('conversation.session.header.views.actions',挂会话)
        上下文.slots.inject('sidebar.right.tab.guide.actions',挂右栏)

default=入口定制界面插件
