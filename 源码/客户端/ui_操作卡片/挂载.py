'登记卡片框架、提议行和正文注册表'
from .卡片 import 操作卡片尾
from .提议行 import 提议行

__all__=['挂载操作卡片','登记界面','获取智能体']


def 获取智能体(上下文,会话标识):
    '把会话标识解析成这一棵树上的智能体。找不到则没有'
    return 上下文.agents.获取(会话标识)


def 登记界面(上下文):
    '回合尾和提议行跟这一界面纤程走'

    def 注入尾(会话标识):
        '这一会话上的正文服务和操作。读投影要的会话面与标识都在这里给'

        def 行动(调用号,动词,载荷=None):
            '把用户操作发给这一会话的卡片'
            智能体=获取智能体(上下文,会话标识)
            if 智能体 is None:
                return None
            return 上下文.actionCards.动作(智能体,调用号,动词,载荷)

        return {
            '会话标识':会话标识,
            '操作卡片':上下文.actionCards,
            '会话面':上下文.sessions,
            'act':行动,
        }

    def 登记尾():
        '等回合尾槽出现再登记'
        return 上下文.slots.register({
            'name':'conversation.chat.turnTail',
            'id':'@deepseek-ai/dsh-client-ui-action-cards',
            'inject':注入尾,
        },操作卡片尾)

    上下文.slots.inject('conversation.chat.turnTail',登记尾)

    def 登记行():
        '提议调用的过程行'
        return 上下文.slots.register({
            'name':'tool.call.toolview',
            'key':'propose_action',
        },提议行)

    上下文.slots.inject('tool.call.toolview',登记行)


def 挂载操作卡片(上下文,贡献=None):
    '登记界面。操作走同一上下文上的 actionCards'
    登记界面(上下文)
    return None
