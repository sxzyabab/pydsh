'把侧栏列与窗框左上控件登记进这一棵树'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..ui_槽位 import 登记表工具
lazy from . import 约定,侧栏根,头部前置控件
lazy from .侧栏规格 import 面板登记,侧栏变了
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['侧边栏界面插件']


class 面板源:
    '侧栏面板清单。状态在源上，变化走 context 广播'
    def __init__(自身,上下文:上下文):
        '起初没有面板'
        自身.上下文=上下文
        自身.清单=()

    def 读快照(自身)->tuple:
        '当前面板清单。两次变化之间是同一个对象'
        return 自身.清单

    def 设(自身,下一批:tuple):
        '换整份清单'
        自身.清单=下一批
        自身.上下文.广播(侧栏变了)


class 侧边栏界面插件:
    '同步全局面板，并注入侧栏列和窗框左上控件'
    依赖=['slots','layout','uiWorkspace','shortcuts']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '同步全局面板，再注入侧栏列和窗框左上控件'
        上下文=自身.上下文
        面板=面板源(上下文)

        def 同步面板():
            '从 sidebar.panellist 的胜出条目重建元数据'
            下一批=[]
            for 条目 in 上下文.slots.entriesOfSlot('sidebar.panellist'):
                选项=条目['options']
                身份=选项['id']
                序=选项['order'] if 'order' in 选项 else None
                if 序 is None:
                    序=0
                标签源=选项['label'] if 'label' in 选项 else None
                标签=登记表工具.解析槽标签(标签源)
                if 标签 is None:
                    标签=身份
                下一批.append(面板登记(标识=身份,顺序=序,标签=标签))

            def 行序(行:面板登记)->object:
                '按登记顺序升序，平局保持登记顺序'
                return 行.顺序
            下一批.sort(key=行序)
            上一=面板.读快照()
            if len(上一)==len(下一批):
                相同=True
                下标=0
                while 下标<len(上一):
                    旧=上一[下标]
                    新=下一批[下标]
                    if 旧!=新:
                        相同=False
                        break
                    下标=下标+1
                if 相同:
                    return
            面板.设(tuple(下一批))

        def 订面板条目()->object:
            '面板登记变化时重算'
            return 上下文.slots.subscribe('sidebar.panellist',同步面板)
        上下文.副作用(订面板条目,'ui-sidebar: panel entries')

        def 注入面(*位置参数:object)->dict:
            '开新会话、切换侧栏、选面板，以及面板清单、快捷键与布局服务'

            def 开新会话(工作区标识:object=None):
                '交给工作区 UI。不传工作区时沿用当前会话，再退到最近的'
                上下文.uiWorkspace.startSession(工作区标识)

            def 切换侧栏():
                '交给布局服务折叠或展开'
                上下文.layout.切换侧栏()

            def 选面板(身份:object):
                '交给布局选中主面板'
                上下文.layout.选择主面板(身份)
            return {
                'startSession':开新会话,
                'toggleSidebar':切换侧栏,
                'selectPanel':选面板,
                '面板源':面板,
                '快捷键':上下文.shortcuts,
                '布局':上下文.layout,
            }

        def 挂槽()->object:
            '声明侧栏子槽并登记侧栏根'
            return 上下文.slots.register({
                'name':'sidebar',
                'children':约定.槽位.子槽,
                'inject':注入面,
            },侧栏根.侧栏根)
        上下文.slots.inject('sidebar',挂槽)

        def 挂前置()->object:
            '侧栏完全藏起时，把打开和新建放到窗框左上'
            return 上下文.slots.register({
                'name':'shell.leading',
                'inject':注入面,
            },头部前置控件.头部前置控件)
        上下文.slots.inject('shell.leading',挂前置)
        同步面板()
