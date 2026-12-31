'常驻会话骨架：页眉槽与内容工厂，跨无会话切换保持挂载'
from __future__ import annotations
lazy from pywebbridge.元素 import div
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_渲染器 import 页面节点工具
lazy from .主面板 import 主面板规格工具
lazy from .样式_会话根 import 样式模块,所有样式

__all__=['会话根','所有样式']

会话变了='session/view-invalidated'#界面会话广播
对话变了='conversation/session-changed'#对话绑定广播
会话列表变了='session/list-changed'#会话列表适配层广播


class 会话根(组件):
    '''常驻会话骨架。页眉和内容工厂跨无会话切换保持挂载。
    根是会话框，data-phase 写在根上；
    内容工厂按阶段与英雄态重建，页眉只换份额。'''
    __样式表__=所有样式
    必需份额=('会话面','renderSlot','renderFactorySlot')
    __监听事件__=(会话变了,对话变了,会话列表变了)#会话、对话或列表变了就换自己这一棵

    def 渲染(自身)->object:
        '阶段写在根上，样式按阶段选布局；页眉在上，内容工厂填余下'
        规格=主面板规格工具.读规格(自身.属性)
        子=list(页面节点工具.收集节点(自身.属性['renderSlot']('conversation.header',{})))
        内容=自身.属性['renderFactorySlot'](
            'conversation.content',{
                'variant':'main',
                'phase':规格.阶段,
                'hero':规格.英雄,
            })
        for 节点 in 页面节点工具.收集节点(内容):
            子.append(节点)
        return div({
            'class':'root',
            'data-dsh-css':样式模块,
            'data-phase':规格.阶段,
        },*子)
