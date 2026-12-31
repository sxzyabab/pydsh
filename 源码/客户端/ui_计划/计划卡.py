'回合尾的已提交计划卡，以及待审计划的查看全文入口'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import span
lazy from .计划 import 已提交计划,待审计划
lazy from .计划元素 import 计划卡按钮,查看全文按钮
lazy from .计划预览 import 所有样式,样式模块#卡片与正文同一份样式表

lazy from ..ui_基础界面组件 import 组件

__all__=['已提交计划卡','待审计划入口']

聊天变了='conversation/session-changed'#对话绑定广播，计划来自这份聊天快照


@数据类(frozen=True)
class 回合计划列:
    '这一回合按调用顺序列出的已提交计划'
    计划列:tuple

    @classmethod
    def 从份额(类,属性:dict)->回合计划列:
        '回合号与聊天快照只在这里读一次。快照没有节点存储时这一轮没有卡片'
        回合=int(属性['turn']['turn'])
        快照=属性['聊天目标'].取快照()
        节点存储=快照.get('nodes') if isinstance(快照,dict) else None
        if 节点存储 is None:
            原始列=()
        else:
            原始列=节点存储.turnData(回合,'submitted-plan') or ()
        return 类(tuple(已提交计划.从原始(值) for 值 in 原始列))


class 已提交计划卡(组件):
    '一个已完成回合里提交过的计划，按调用顺序逐张列出'
    必需份额=('聊天目标','openPlan','turn')
    __样式表__=所有样式
    __监听事件__=(聊天变了,)#这一回合的计划来自整份聊天快照

    def 渲染(自身)->object:
        '计划卡一行排下来。没有计划就交一个不占位置的空壳'
        计划列=回合计划列.从份额(自身.属性).计划列
        if len(计划列)==0:
            return span({'style':'display:contents'})
        卡列=[]
        for 计划 in 计划列:#每张卡把自己的点击回调写进属性，建树那一次就挂好
            读屏标签=f'打开计划：{计划.文档.标题}'
            卡列.append(计划卡按钮(计划,读屏标签,样式模块,自身.打开(计划.调用标识)))
        return span({'class':'cards','data-dsh-css':样式模块},*卡列)

    def 打开(自身,调用标识:str)->可调用:
        '点击时才去读打开器，换过一个也能用'

        def 被点击(_事件:object=None):
            '打开这份计划'
            自身.属性['openPlan'](调用标识)
        return 被点击


class 待审计划入口(组件):
    '待审计划那一行的查看全文按钮。审阅内容与请求键都由份额给，这一行自己不持状态'
    必需份额=('review','requestKey','openReview')

    def 渲染(自身)->object:
        '一颗按钮。点击回调随描述一次挂好'
        return 查看全文按钮(样式模块,自身.打开审阅)

    def 打开审阅(自身,事件:object=None):
        '交给侧栏打开这份审阅'
        审阅=待审计划.从原始(自身.属性['review'])
        自身.属性['openReview'](审阅,自身.属性['requestKey'])
