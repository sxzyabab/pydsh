from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from . import (
    工作流定义,
    异常,
    运行规格,
    运行面板,
    样式_面板,
)
from .工作流定义 import 工作流运行定义
from .运行面板 import 工作流运行面板
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '工作流运行界面插件',
    '工作流定义','运行规格','运行面板','样式_面板','异常','工作流运行定义','工作流运行面板',
]


class 工作流运行界面插件:
    '登记工作流定义，以及 workflow-run 聊天节点'
    依赖=['uiConversation','uiWorkspace','slots','sessions','uiSession']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        上下文.uiConversation.events.register(工作流运行定义)
        def 登记节点()->object:
            '等 conversation.chat.node 出现后登记渲染器'
            def 打开会话(目标:object):
                '把目标会话交给工作区打开'
                上下文.uiWorkspace.openSession(目标)
                return
            def 注入(*位置参数:object)->dict:
                '打开子会话，并交出会话面与统一状态'
                return {
                    'openSession':打开会话,
                    '会话面':上下文.sessions,
                    'uiSession':上下文.uiSession,
                }
            return 上下文.slots.register({
                'name':'conversation.chat.node',
                'key':'workflow-run',
                'inject':注入,
            },工作流运行面板)
        上下文.slots.inject('conversation.chat.node',登记节点)
        return

default=工作流运行界面插件

