'消息引用的浏览器半边：引用规则、引用原文与用户文本节点'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import ui_已引用用户文本
lazy from .引用规则 import 引用规则
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['消息引用插件']

class 消息引用插件:
    '登记引用规则和用户文本节点'
    依赖=['slots','sessions','uiConversation']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        def 登记规则()->object:
            '用户文本里的引用规则'
            return 上下文.uiConversation.userText.register(引用规则)
        上下文.副作用(登记规则,'message-quotes: UserText rule')

        def 登记节点()->object:
            '用户文本里的引用节点'
            return 上下文.slots.register({
                'name':'conversation.user.text.node',
                'key':'quote',
                'priority':100,
            },ui_已引用用户文本)
        上下文.slots.inject('conversation.user.text.node',登记节点)

default=消息引用插件
