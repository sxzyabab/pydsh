'会话面板里的侧边对话分区：一行一场，点开页签，右键开侧边聊天菜单'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import button,div,p,span,text
lazy from ...客户端.ui_基础界面组件 import 组件,文本度量工具,状态点标记,状态点状态
lazy from ...基础设施.通用工具 import 当前毫秒
lazy from .资源 import 生成侧边会话地址
lazy from .样式_侧边聊天 import 样式模块,所有样式
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['侧边对话分区','分区标识','分区标题','登记分区']

分区标识='sidechat'#分区身份，与上游一致
分区槽名='conversation.session.panel.section'
会话列表变了='session/list-changed'
工作区列表变了='workspaces/changed'
时间单位={'minutes':'分钟','hours':'小时','days':'天','months':'个月','years':'年'}


def 分区标题()->str:
    '分区标题行上的字'
    return '侧边对话'


def 时间标签(更新于:object)->str:
    '刚刚，或几分钟、小时、天'
    桶=文本度量工具.相对时间(更新于,当前毫秒())
    if 桶['unit']=='now':
        return '刚刚'
    return f"{桶['n']}{时间单位[桶['unit']]}"


class 侧边对话分区(组件):
    '只列未归档、且来源自己记过的侧边对话'
    __样式表__=所有样式
    必需份额=('会话标识','会话面','uiSession','工作区','侧边栏','菜单触发')
    __监听事件__=(会话列表变了,工作区列表变了)

    def 读行(自身,列表:dict,归档:set)->list:
        '来源投影里的子会话按记录顺序，再按列表行取标题与时间'
        绑定=自身.属性['会话面'].binding(自身.属性['会话标识'])
        if 绑定==None:
            return []
        标识表=绑定.session.projections.面('sideConversations').取快照() or []
        行=[]
        for 子标识 in 标识表:
            if 子标识 in 归档:
                continue
            摘要=列表['byId'].get(子标识)
            if 摘要!=None:
                行.append(摘要)
        return 行

    def 点开(自身,子标识:str)->可调用:
        '点一行就在来源的右栏里打开这场侧边对话'
        来源=自身.属性['会话标识']

        def 打开(_事件:object=None):
            自身.属性['侧边栏'].在会话打开资源(
                来源,生成侧边会话地址(子标识),{'kind':'sidechat'})
        return 打开

    def 状态点(自身,摘要:dict)->object:
        '等待交互压过运行，运行压过空闲'
        状态=自身.属性['uiSession'].读状态(摘要['sessionId'])
        待处理=None if 状态==None else 状态.get('pendingInteraction')
        等待=待处理!=None and 待处理.get('kind') in ('approval','plan-review','question')
        if 等待:
            return 状态点标记(状态点状态.警告,'dot',10)
        if 摘要.get('running') is True or (状态!=None and 状态.get('running') is True):
            return 状态点标记(状态点状态.进行中,'dot',10)
        return 状态点标记(状态点状态.空闲,'dot',10)

    def 行描述(自身,摘要:dict)->object:
        '一行：状态点、标题、文本度量工具.相对时间。右键交给侧边对话菜单'
        目标={
            'sessionId':摘要['sessionId'],'title':摘要.get('title') or '',
            'displayTitle':摘要['displayTitle'],
        }
        属性={
            'type':'button','class':'row','data-dsh-css':样式模块,
            'data-sidechat-row':'','被点击时':自身.点开(摘要['sessionId']),
        }
        属性.update(自身.属性['菜单触发']({'kind':分区标识,'value':目标}))
        return button(属性,
            span({'class':'rowMark','aria-hidden':'true'},自身.状态点(摘要)),
            span({'class':'rowTitle','data-dsh-css':样式模块},text(摘要['displayTitle'])),
            span({'class':'rowTime','data-dsh-css':样式模块},
                text(时间标签(摘要.get('updatedAt') or 0))),
        )

    def 渲染(自身)->object:
        '没有未归档的侧边对话时写一行空态'
        归档=set(自身.属性['工作区'].归档会话标识列)
        行=自身.读行(自身.属性['会话面'].list.取快照(),归档)
        if len(行)==0:
            return p({'class':'empty','data-dsh-css':样式模块},text('还没有侧边对话'))
        return div({'class':'rows','data-dsh-css':样式模块},
            *[自身.行描述(摘要) for 摘要 in 行])


def 登记分区(上下文:上下文,侧边栏:object,菜单触发:可调用)->object:
    '等分区槽声明出现后登记这一块。菜单触发是右键菜单的手势属性'
    def 注入(会话标识:str,*位置参数:object)->dict:
        '分区读来源投影、列表、状态与归档集，全部按服务对象现读'
        return {
            '会话面':上下文.sessions,
            'uiSession':上下文.uiSession,
            '工作区':上下文.workspaceRegistry,
            '侧边栏':侧边栏,
            '菜单触发':菜单触发,
        }

    def 登记()->object:
        '本分区登记一条，标题由槽位标签读'
        return 上下文.slots.register({
            'name':分区槽名,
            'id':分区标识,
            'order':220,
            'label':分区标题,
            'inject':注入,
        },侧边对话分区)
    return 上下文.slots.inject(分区槽名,登记)
