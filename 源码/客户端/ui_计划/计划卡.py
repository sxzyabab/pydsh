'回合尾的已提交计划卡，以及待审计划的查看全文入口'
from pywebbridge.元素 import span
from .计划元素 import 计划卡按钮,查看全文按钮
from .计划预览 import 所有样式,样式模块#卡片与正文同一份样式表

from ..ui_基础界面组件 import 组件

__all__=['已提交计划卡','待审计划入口']

聊天变了='conversation/session-changed'#对话绑定广播，计划来自这份聊天快照


def 回合号(属性):
    '这一轮要读的那一回合的号。键控座位与座位钩子都要它，取一处'
    return str(属性['turn']['turn'])


class 已提交计划卡(组件):
    '一个已完成回合里提交过的计划，按调用顺序逐张列出'
    必需份额=('聊天目标','openPlan','turn')
    __样式表__=所有样式
    __监听事件__=(聊天变了,)#这一回合的计划来自整份聊天快照

    def 渲染(自身):
        '计划卡一行排下来。没有计划就交一个不占位置的空壳'
        快照=自身.属性['聊天目标'].取快照()
        节点存储=快照.get('nodes') if isinstance(快照,dict) else None
        计划列=None if 节点存储 is None else 节点存储.turnData(int(回合号(自身.属性)),'submitted-plan')
        计划列=计划列 or []
        if not 计划列:
            return span({'style':'display:contents'})
        卡列=[]
        for 计划 in 计划列:#每张卡把自己的点击回调写进属性，建树那一次就挂好
            卡列.append(计划卡按钮(计划,f'打开计划：{计划["title"]}',样式模块,自身.打开(计划['callId'])))
        return span({'class':'cards','data-dsh-css':样式模块},*卡列)

    def 打开(自身,调用标识):
        '点击时才去读打开器，换过一个也能用'

        def 被点击(_事件=None):
            '打开这份计划'
            自身.属性['openPlan'](调用标识)
        return 被点击


class 待审计划入口(组件):
    '待审计划那一行的查看全文按钮。审阅内容与请求键都由份额给，这一行自己不持状态'
    必需份额=('review','requestKey','openReview')
    __样式表__=所有样式

    def 渲染(自身):
        '一颗按钮。点击回调随描述一次挂好'
        return 查看全文按钮(样式模块,自身.打开审阅)

    def 打开审阅(自身,事件=None):
        '交给侧栏打开这份审阅'
        自身.属性['openReview'](自身.属性['review'],自身.属性['requestKey'])
