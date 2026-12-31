'input dock 里的任务条与它挂靠的投影'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..异常 import 对话错误
lazy from pywebbridge.元素 import button,div,li,section,span,text,ul
lazy from ...ui_基础界面组件 import 具名图标
lazy from ...ui_基础界面组件 import 状态点标记
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_渲染器 import 页面节点工具
lazy from ..骨架.样式_待办面板 import 样式模块,所有样式
if 仅类型检查:
    from ....依赖.cordis import 上下文
__all__=['待办面板','待办停靠','待办停靠条目','所有样式']

投影变了='session/projections-invalidated'#投影集合广播

待办停靠条目={
    'name':'conversation-todo-dock',
    'inject':['slots'],
    'apply':None,
}


@数据类(frozen=True)
class 待办状态:
    '''一条待办在界面上的三样读法：共享状态点的形态、中文说明与原始状态。
    状态只有 completed、in_progress、pending 三种，其余是上游契约之外的值。'''
    点态:str
    说明:str
    原始:str


class 待办工具:
    '待办清单的纯操作：状态换算、进度文案与登记'

    @staticmethod
    def 读状态(状态:object)->待办状态:
        '待办状态对应的三样读法。未知状态直接失败'
        if 状态=='completed':
            return 待办状态(点态='done',说明='已完成',原始=状态)
        if 状态=='in_progress':
            return 待办状态(点态='ongoing',说明='进行中',原始=状态)
        if 状态=='pending':
            return 待办状态(点态='idle',说明='待处理',原始=状态)
        raise 对话错误('unreachable todo status: '+str(状态))

    @staticmethod
    def 进度说明(待办列:list)->str:
        '非零的完成、进行中、待处理，用间隔点连起来'
        完成=0
        进行=0
        for 项 in 待办列:
            if 项.get('status')=='completed':
                完成+=1
            elif 项.get('status')=='in_progress':
                进行+=1
        待=len(待办列)-完成-进行
        段=[]
        if 完成>0:
            段.append(str(完成)+' 已完成')
        if 进行>0:
            段.append(str(进行)+' 进行中')
        if 待>0:
            段.append(str(待)+' 待处理')
        return '\u2002·\u2002'.join(段)

    @staticmethod
    def 登记(上下文:上下文)->可调用:
        '登记到 conversation.input.dock，序 0'
        def 挂上()->可调用:
            '等停靠洞'
            def 注入(会话标识:object,*位置参数:object)->dict:
                '这一会话的投影服务'
                绑定=上下文.sessions.binding(会话标识)
                if 绑定 is None:
                    raise 对话错误('todo dock: session "'+str(会话标识)+'" resolved no binding')
                return {'投影':绑定.session.projections}
            return 上下文.slots.inject('conversation.input.dock',lambda: 上下文.slots.register({
                'name':'conversation.input.dock',
                'id':'todo',
                'order':0,
                'inject':注入,
            },待办停靠))
        return 挂上()


class 待办面板(组件):
    '输入停靠里的任务条。空清单藏起'
    __样式表__=所有样式
    必需份额=('投影',)
    __监听事件__=(投影变了,)#待办投影变了就换这一节

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记展开态'
        合并=dict(属性) if isinstance(属性,dict) else {}
        合并.update(关键字参数)
        super().__init__(合并)
        自身.收起=True

    def 渲染(自身)->object:
        '任务条外面是一节，空清单时整节藏起；头部与清单按展开态画'
        待办列=自身.属性['投影'].面('todos').取快照() or []
        属性={
            'class':'root',
            'data-dsh-css':样式模块,
            'data-testid':'todo-panel',
            'aria-label':'任务',
        }
        if len(待办列)==0:
            属性['hidden']=True
            return section(属性)
        return section(属性,div({'class':'body','data-dsh-css':样式模块},
            自身.画头(待办列),自身.计算清单(待办列)))

    def 计算清单(自身,待办列:list)->object:
        '展开时按状态排行'
        行=[]
        if not 自身.收起:
            for 项 in 待办列:
                读法=待办工具.读状态(项.get('status'))
                行.append(li({
                    'class':'item',
                    'data-dsh-css':样式模块,
                    'data-status':项.get('status') or '',
                },span({
                    'class':'glyph',
                    'data-dsh-css':样式模块,
                    'role':'img',
                    'aria-label':读法.说明,
                },状态点标记(状态=读法.点态)),span({
                    'class':'content',
                    'data-dsh-css':样式模块,
                },项.get('content') or '')))
        属性={'class':'list','data-dsh-css':样式模块}
        if 自身.收起:
            属性['hidden']=True
        return ul(属性,*行)

    def 画头(自身,待办列:list)->object:
        '箭头、标题、进度与折叠箭头'
        箭头图=具名图标.上chevron14 if 自身.收起 else 具名图标.下chevron14
        return button({
            'type':'button',
            'class':'header',
            'data-dsh-css':样式模块,
            'aria-expanded':'false' if 自身.收起 else 'true',
            '被点击时':自身.切换,
        },
            span({'class':'lead','data-dsh-css':样式模块,'aria-hidden':'true'},具名图标.清单14({})),
            span({'class':'title','data-dsh-css':样式模块},'任务'),
            span({'class':'progress','data-dsh-css':样式模块},text(待办工具.进度说明(待办列))),
            span({'class':'chevron','data-dsh-css':样式模块,'aria-hidden':'true'},箭头图({})),
        )

    def 切换(自身,事件:object=None):
        '展开或收起'
        自身.收起=not 自身.收起
        自身.刷新()


class 待办停靠(组件):
    '投影里的当前待办。面板自己读投影并听变化'
    __样式表__=所有样式
    必需份额=('投影',)

    def 子组件(自身)->tuple:
        '只把投影交给面板。'
        return (('面板',待办面板,{'投影':自身.属性['投影']}),)

    def 渲染(自身)->object:
        '用 contents 把面板坑接进停靠。'
        return span({'style':'display:contents'},*页面节点工具.收集节点(自身.取坑('面板')))


待办停靠条目['apply']=待办工具.登记
