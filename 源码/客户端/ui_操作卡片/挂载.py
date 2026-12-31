'登记卡片框架与提议行。正文表与用户操作都由 交互.操作卡片 的 actionCards 服务持有'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .卡片 import 操作卡片尾
lazy from .提议行 import 提议行,提议工具名
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['操作卡片挂载']


class 操作卡片挂载:
    '''把操作卡片的界面挂上这一棵 Cordis 树。

    正文表与用户操作都走同一上下文上的 actionCards 服务，本类只负责槽位登记与
    会话标识到在线智能体的解析，不另存一份正文表。'''

    def __init__(自身,上下文:上下文):
        '记下这一棵树的上下文'
        自身.上下文=上下文

    def 获取智能体(自身,会话标识:object)->object:
        '把会话标识解析成这一棵树上的智能体。找不到则没有'
        return 自身.上下文.agents.获取(会话标识)

    def 行动(自身,会话标识:object,调用号:object,动词:object,载荷:object=None)->object:
        '把一次用户操作发给这一会话的卡片。会话上没有在线智能体时不发'
        智能体=自身.获取智能体(会话标识)
        if 智能体 is None:
            return None
        return 自身.上下文.actionCards.动作(智能体,调用号,动词,载荷)

    def 注入尾(自身,会话标识:object)->dict:
        '这一会话上的正文服务和操作。读投影要的会话面与标识都在这里给'

        def 行动(调用号:object,动词:object,载荷:object=None)->object:
            '这张卡片上的一次用户操作'
            return 自身.行动(会话标识,调用号,动词,载荷)

        return {
            '会话标识':会话标识,
            '操作卡片':自身.上下文.actionCards,
            '会话面':自身.上下文.sessions,
            'act':行动,
        }

    def 登记界面(自身):
        '回合尾和提议行跟这一界面纤程走'
        上下文=自身.上下文

        def 登记尾()->object:
            '等回合尾槽出现再登记'
            return 上下文.slots.register({
                'name':'conversation.chat.turnTail',
                'id':'@deepseek-ai/dsh-client-ui-action-cards',
                'inject':自身.注入尾,
            },操作卡片尾)

        上下文.slots.inject('conversation.chat.turnTail',登记尾)

        def 登记行()->object:
            '提议调用的过程行，按工具名键控'
            return 上下文.slots.register({
                'name':'tool.call.toolview',
                'key':提议工具名,
            },提议行)

        上下文.slots.inject('tool.call.toolview',登记行)
