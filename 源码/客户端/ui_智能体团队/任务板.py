'共享任务分区：把这一场会话的 agentTeam 投影画成可展开的任务行'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,p,span,text
lazy from ..ui_基础界面组件 import 组件,状态点标记,状态点所有样式
lazy from ..ui_基础界面组件 import 具名图标
lazy from .槽位 import 投影键,会话变了,投影变了
lazy from .样式_任务板 import 样式模块,所有样式

__all__=['共享任务分区','任务行态']

状态点表={#任务状态到共享状态点
    'pending':'idle','in_progress':'ongoing','completed':'done',
}#状态点表结束


@数据类(frozen=True)
class 任务行态:
    '一行任务这一轮要画的东西。标识与标题来自投影，其余由这里算好'
    标识:object
    标题:str
    状态:str
    展开:bool
    被阻塞:bool
    说明:str
    负责人:str


class 共享任务分区(组件):
    'conversation.session.panel.section 的 shared-tasks 条目。同一时刻只展开一条'
    __样式表__=(*所有样式,*状态点所有样式)
    必需份额=('会话面','会话标识')
    __监听事件__=(投影变了,会话变了)#投影或界面会话变了就重读这一场

    def __init__(自身,属性:dict):
        '只留展开的那一条'
        super().__init__(属性)
        自身.展开标识=None

    def 读投影(自身)->object:
        '这一场会话的 agentTeam 投影。绑定不在线或投影没登记时是 None'
        绑定=自身.属性['会话面'].binding(自身.属性['会话标识'])
        if 绑定 is None:
            return None
        return 绑定.session.projections.面(投影键).取快照()

    def 排任务(自身,原始列:list)->list:
        '进行中在前，待处理居中，已完成按源序倒过来。墓碑不进投影'
        进行=[]
        待处理=[]
        已完成=[]
        for 项 in 原始列:
            状态=项.get('status')
            if 状态=='in_progress':
                进行.append(项)
            elif 状态=='pending':
                待处理.append(项)
            elif 状态=='completed':
                已完成.append(项)
        已完成.reverse()
        return 进行+待处理+已完成

    def 读行(自身,任务:dict)->任务行态:
        '把投影里的一条任务收成行态。没有负责人时写未分配'
        标识=任务.get('id')
        状态=任务.get('status')
        if 状态 not in 状态点表:
            状态='pending'
        说明=任务.get('description')
        return 任务行态(
            标识=标识,
            标题=str(任务.get('subject') or ''),
            状态=状态,
            展开=标识==自身.展开标识,
            被阻塞=状态=='pending' and 任务.get('ready') is not True,
            说明=说明 if isinstance(说明,str) else '',
            负责人=str(任务.get('ownerName') or 任务.get('ownerId') or '未分配'),
        )

    def 渲染(自身)->object:
        '没开启或没任务时交收束标记，样式表据此把整块分区藏掉'
        投影=自身.读投影()
        if not isinstance(投影,dict) or 投影.get('enabled') is not True:
            return span({'class':'收束标记','data-dsh-css':样式模块,
                'style':'display:contents'})
        失败=投影.get('failure')
        任务列=[] if not isinstance(投影.get('tasks'),list) else 自身.排任务(投影['tasks'])
        if len(任务列)==0 and 失败 is None:
            return span({'class':'收束标记','data-dsh-css':样式模块,
                'style':'display:contents'})
        子=[]
        if 失败 is not None:
            子.append(div({'class':'failure','data-dsh-css':样式模块,
                'role':'status'},text('任务记录无效：'+str(失败))))
        for 任务 in 任务列:
            子.append(自身.画行(自身.读行(任务)))
        return div({'class':'root','data-dsh-css':样式模块},*子)

    def 画行(自身,行态:任务行态)->object:
        '一行是状态点、标题与箭头。展开的那一条下面接详情'
        箭头=具名图标.上chevron14({}) if 行态.展开 else 具名图标.下chevron14({})
        行=button({
            'type':'button','class':'row','data-dsh-css':样式模块,
            'aria-expanded':'true' if 行态.展开 else 'false',
            '被点击时':自身.点击_行(行态.标识),
        },
            span({'class':'glyph','data-dsh-css':样式模块,'aria-hidden':'true'},
                状态点标记(状态=状态点表[行态.状态])),
            span({'class':'subject','data-dsh-css':样式模块,
                'title':行态.标题},text(行态.标题)),
            span({'class':'chevron','data-dsh-css':样式模块,
                'aria-hidden':'true'},箭头),
        )
        if 行态.展开 is not True:
            return div({'class':'item','data-dsh-css':样式模块},行)
        return div({'class':'item','data-dsh-css':样式模块},行,自身.画详情(行态))

    def 画详情(自身,行态:任务行态)->object:
        '详情只放存在的整段说明，阻塞说明与负责人各占一行'
        子=[]
        if 行态.说明!='':
            子.append(p({'class':'description','data-dsh-css':样式模块},
                text(行态.说明)))
        if 行态.被阻塞 is True:
            子.append(p({'class':'blocked','data-dsh-css':样式模块},
                text('被依赖阻塞')))
        子.append(p({'class':'owner','data-dsh-css':样式模块},
            span({'class':'ownerLabel','data-dsh-css':样式模块},text('负责人：')),
            span({'class':'ownerValue','data-dsh-css':样式模块,
                'title':行态.负责人},text(行态.负责人)),
        ))
        return div({'class':'details','data-dsh-css':样式模块},*子)

    def 点击_行(自身,标识:object)->可调用:
        '点这一行开合它的详情。换一行就收起上一行'
        def 行被点击(_事件:object=None):
            '同一行再点一次收起'
            if 自身.展开标识==标识:
                自身.展开标识=None
            else:
                自身.展开标识=标识
            自身.刷新()
        return 行被点击
