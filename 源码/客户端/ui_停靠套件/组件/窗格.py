'一块停靠窗格：标签条在上，正文在下。正文由嵌入方回调交出，可能是一个页面节点'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import div,p,section
lazy from ...ui_基础界面组件 import 组件
lazy from ..引擎.树 import 取标签
lazy from .标签条 import 标签条
lazy from .渲染 import 停靠变了,所有样式,样式模块
if 仅类型检查:
    from pywebbridge import 元素,JavaScript对象

__all__=['标签面板']


class 标签面板(组件):
    '一块停靠窗格：标签条在上，正文在下'
    __样式表__=所有样式
    __监听事件__=(停靠变了,)#布局快照变了就换这一块

    def 子组件(自身)->tuple:
        '条带交给渲染器安放，占自己的坑'
        return (('条',标签条,{
            'state':自身.属性['state'],
            'pane':自身.属性['pane'],
            'callbacks':自身.属性['callbacks'],
        }),)

    def 渲染(自身)->元素:
        '窗格框、条带的坑与正文壳。空窗格写一句空态'
        状态=自身.属性['state']
        窗格=自身.属性['pane']
        回调=自身.属性['callbacks']
        活动=状态['activePaneId']==窗格['id']
        身子=[]
        if 窗格['activeTabId'] is None:
            身子.append(p({'class':'empty','data-dsh-css':样式模块},回调['labels']['emptyPane']))
        else:
            正文=回调['renderTab'](取标签(状态,窗格['activeTabId']))
            if 正文 != None:
                身子.append(正文)
        return section({
            'class':'tabHost pane',
            'data-dsh-css':样式模块,
            'data-dockkit-pane':窗格['id'],
            'data-dockkit-pane-active':'' if 活动 else None,
            'tabIndex':-1,
            '被点击时':自身.点击_窗格,
        },
            自身.取坑('条'),
            div({'class':'tabHostBody paneBody','data-dsh-css':样式模块},*身子),
        )

    def 点击_窗格(自身,_事件:JavaScript对象|None=None):
        '点在这块窗格上，且还不是活动窗格，就聚焦它'
        状态=自身.属性['state']
        窗格=自身.属性['pane']
        if 状态['activePaneId']!=窗格['id']:
            自身.属性['callbacks']['onFocusPane'](窗格['id'])
