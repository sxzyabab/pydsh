'队列停靠的登记条目'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..异常 import 对话错误
lazy from .队列停靠 import 队列停靠
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['队列停靠条目','队列登记']

队列停靠条目={
    'name':'conversation-queue-dock',
    'inject':['slots','conversation','sessions','uiConversation'],
    'apply':None,
}


class 队列登记:
    '把队列停靠挂到 conversation.input.dock 上'

    @staticmethod
    def 应用(上下文:上下文)->object:
        '登记队列停靠。动作走会话作用域里的 conversation'
        def 挂上()->object:
            '等输入停靠洞'
            def 注入(会话标识:str,*位置参数:object)->dict:
                '更新队列、通知和读图'
                作用域=上下文.sessions.scope(会话标识)
                if 作用域 is None:
                    raise 对话错误('queue dock: session "'+str(会话标识)+'" resolved no scope')
                会话=作用域.get('conversation')
                if 会话 is None:
                    raise 对话错误('queue dock: conversation service unavailable')
                绑定=上下文.sessions.binding(会话标识)
                if 绑定 is None:
                    raise 对话错误('queue dock: session "'+str(会话标识)+'" resolved no binding')
                def 通知(级别:str,文本:str):
                    '写到这份输入壳'
                    面=会话.input
                    if hasattr(面,'供'):
                        面.供(作用域).notify(级别,文本)
                    elif hasattr(面,'for_'):
                        面.for_(作用域).notify(级别,文本)
                return {
                    'updateQueue':lambda 项标识,动作:会话.updateQueue(项标识,动作),
                    'notify':通知,
                    'loadImage':lambda 附件:上下文.uiConversation.imageUrl(会话标识,附件),
                    '投影':绑定.session.projections,
                    '会话':绑定.session,
                }
            return 上下文.slots.inject('conversation.input.dock',lambda: 上下文.slots.register({
                'name':'conversation.input.dock',
                'id':'queue',
                'order':20,
                'inject':注入,
            },队列停靠))
        return 挂上()


队列停靠条目['apply']=队列登记.应用
