'队列停靠的登记条目'
from ..异常 import 对话错误
from .队列停靠 import 队列停靠

__all__=['队列停靠条目','应用队列']

队列停靠条目={
    'name':'conversation-queue-dock',
    'inject':['slots','conversation','sessions','uiConversation'],
    'apply':None,
}

def 应用队列(上下文):
    '登记队列停靠。动作走会话作用域里的 conversation'
    def 登记():
        '等输入停靠洞'
        def 注入(会话标识,*位置参数):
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
            def 通知(级别,文本):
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
    return 登记()

队列停靠条目['apply']=应用队列
