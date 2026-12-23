'工作流运行面板：运行与阶段按状态展开或收起'
from __future__ import annotations
from collections.abc import Callable as 可调用
from dataclasses import replace as 替换
from pywebbridge.元素 import button,div,section,span
from ..ui_基础界面组件 import 描边图标工具,常规描边
from ..ui_基础界面组件 import 状态点标记
from ..ui_基础界面组件 import 组件
from ..ui_会话 import 状态变了
from .异常 import 工作流运行错误
from .运行规格 import (
    运行读取,
    读数据,
    读工作流运行规格,
    状态词,
    点状态,
    状态计数,
    成员数量,
    初始披露,
    推进披露状态,
    运行数据,
    阶段,
    披露,
    成员,
)
from .样式_面板 import 样式模块 as 样式模块名,所有样式 as 面板样式表

__all__=[
    '工作流运行面板','样式模块名','所有样式',
]

所有样式=面板样式表
右箭头路径='M6 12L9.29289 8.70711C9.68342 8.31658 9.68342 7.68342 9.29289 7.29289L6 4'
上箭头路径='M12 10L8.70711 6.70711C8.31658 6.31658 7.68342 6.31658 7.29289 6.70711L4 10'
会话列表变了='session/list-changed'#会话列表源换值后广播


class 工作流运行面板(运行读取,组件):
    '一次工作流运行。运行与阶段按状态展开或收起'
    __样式表__=面板样式表
    __监听事件__=(会话列表变了,状态变了)#会话列表与会话运行态变了就换自己

    def __init__(自身,属性:dict):
        '只存披露与成员状态'
        super().__init__(属性)
        自身.披露状态=None
        自身.阶段数据=()
        自身.运行事实=None
        自身.可导航={}

    def 渲染(自身)->object:
        '读事实、推进开合，再把整棵描述造出来'
        数据=读数据(自身.属性['node'])
        自身.读事实(数据)
        自身.推进披露()
        return 自身.计算界面(数据)

    def 推进披露(自身):
        '按事实推进运行与各阶段的开合。变了就写回'
        事实行=[]
        for 阶段项,事实 in 自身.阶段数据:
            事实行.append((阶段项.阶段键,事实))
        if 自身.披露状态 is None:
            阶段状态={}
            for 键,事实 in 事实行:
                阶段状态[键]=初始披露(事实)
            自身.披露状态=(初始披露(自身.运行事实),阶段状态)
            return
        当前运行,当前阶段=自身.披露状态
        阶段开新轮=False
        for 键,事实 in 事实行:
            先前=当前阶段.get(键)
            if 先前 is not None and 先前.模式=='clean':
                变了=(
                    事实.模式!='clean'
                    or 事实.成员数!=先前.成员数
                )
                if 变了:
                    阶段开新轮=True
        运行=推进披露状态(当前运行,自身.运行事实)
        if 阶段开新轮 and 自身.运行事实.模式!='clean' and not 运行.打开:
            运行=替换(运行,打开=True)#新阶段的成员已经开跑，运行头必须撑开
        阶段状态={}
        阶段变了=len(当前阶段)!=len(事实行)
        for 键,事实 in 事实行:
            if 键 not in 当前阶段:
                下一=初始披露(事实)
            else:
                下一=推进披露状态(当前阶段[键],事实)
            阶段状态[键]=下一
            if 键 not in 当前阶段 or 下一!=当前阶段[键]:
                阶段变了=True
        if 运行==当前运行 and not 阶段变了:
            return
        自身.披露状态=(运行,阶段状态)

    def 计算界面(自身,数据:运行数据)->object:
        '运行头、阶段列表与卡片属性一起收成一张卡片'
        运行=自身.披露状态[0]
        打开=运行.打开
        折叠侧=(
            span({'class':'separator','data-dsh-css':样式模块名,
                'aria-hidden':'true'}),
            span({'class':'runSummary','data-dsh-css':样式模块名},
                成员数量(自身.运行事实.成员数)),
            span({
                'class':'statusTail',
                'data-dsh-css':样式模块名,
                'data-status':数据.状态,
            },
                状态点标记(状态=点状态(数据.状态)),
                span({},状态词[数据.状态]),
            ),
        )
        头=自身.计算披露头(
            'runHeader','runLeading','runTitle',数据.名称,
            折叠侧,打开,自身.切换运行,
        )
        子=[头]
        if 打开:
            if len(自身.阶段数据)==0:
                列表子=[span({
                    'class':'empty',
                    'data-dsh-css':样式模块名,
                },'没有启动成员')]
            else:
                列表子=[]
                for 阶段项,_ in 自身.阶段数据:
                    披露项=自身.披露状态[1][阶段项.阶段键]
                    列表子.append(自身.计算阶段(阶段项,披露项))
            子.append(div({
                'class':'phaseList',
                'data-dsh-css':样式模块名,
                'data-workflow-part':'',
            },*列表子))
        卡片属性={
            'class':'root',
            'data-dsh-css':样式模块名,
            'data-workflow-run':'',
            'data-run-status':数据.状态,
        }
        if 打开:
            卡片属性['data-open']='true'
        return section(卡片属性,*子)

    def 计算披露头(自身,行类:str,前导类:str,标题类:str,标题:str,折叠侧:tuple,打开:bool,切换:可调用)->object:
        '可点的披露标题行'
        属性={
            'class':行类,
            'data-dsh-css':样式模块名,
            'data-disclosure-row':'',
            'data-expandable':'true',
            'role':'button',
            'tabindex':'0',
            'aria-expanded':'true' if 打开 else 'false',
            'data-workflow-part':'',
            '被点击时':切换,
            '键按下时':自身.按键切换(切换),
        }
        路径=上箭头路径 if 打开 else 右箭头路径
        图标=描边图标工具.描边图标({'size':14},'0 0 16 16',[路径],14,常规描边)
        布局=span({
            'class':'headerContentLayout',
            'data-dsh-css':样式模块名,
        },span({'class':标题类,'data-dsh-css':样式模块名},标题),*折叠侧,
            样式={'display':'flex','align-items':'center',
                'min-width':'0','width':'100%'})
        内容=span({
            'class':'headerContent',
            'data-dsh-css':样式模块名,
        },布局,样式={'min-width':'0'})
        return div(属性,
            span({'class':前导类,'data-dsh-css':样式模块名,
                'aria-hidden':'true'},图标),
            内容,
            样式={'cursor':'pointer'},
        )

    def 按键切换(自身,切换:可调用)->可调用:
        '回车和空格展开或收起'
        def 按键(事件:object):
            '只认回车与空格'
            if 事件.key!='Enter' and 事件.key!=' ':
                return
            事件.preventDefault()
            切换()
        return 按键

    def 计算阶段(自身,阶段项:阶段,披露项:披露)->object:
        '一个阶段的披露头和成员。收起时不建成员节点'
        阶段名=阶段项.名称
        if 阶段名 is None:
            标题='未分阶段'
        elif 阶段名=='':
            标题='空阶段名'
        else:
            标题=阶段名
        计数={}
        for 成员项 in 阶段项.成员表:
            状态=成员项.状态
            if 状态 in 计数:
                计数[状态]=计数[状态]+1
            else:
                计数[状态]=1
        活跃=[]
        for 状态 in ('running','failed','cancelled','interrupted'):
            if 计数.get(状态,0)>0:
                活跃.append(状态)
        if len(活跃)==0:
            摘要=状态计数('completed',计数.get('completed',0))
        else:
            可见=活跃
            if 'interrupted' in 活跃:
                已完成=计数.get('completed',0)
                if 已完成>0:
                    可见=['completed']
                    可见.extend(活跃)
            片段=[]
            for 状态 in 可见:
                片段.append(状态计数(状态,计数[状态]))
            摘要=' · '.join(片段)
        折叠侧=(
            span({'class':'separator','data-dsh-css':样式模块名,
                'aria-hidden':'true'}),
            span({
                'class':'phaseCount',
                'data-dsh-css':样式模块名,
                'data-phase-count':'',
            },成员数量(len(阶段项.成员表))),
            span({
                'class':'phaseStatus',
                'data-dsh-css':样式模块名,
                'data-phase-status-text':'',
            },摘要),
        )
        头=自身.计算披露头(
            'phaseHeader','phaseLeading','phaseTitle',标题,
            折叠侧,披露项.打开,自身.绑切换阶段(阶段项.阶段键),
        )
        子=[头]
        if 披露项.打开:
            成员子=[]
            for 成员项 in 阶段项.成员表:
                if 成员项.子标识 in 自身.可导航:
                    模式=自身.可导航[成员项.子标识]
                else:
                    模式=None
                if 模式 is not None:
                    成员子.append(自身.计算成员钮(成员项,模式))
                else:
                    成员子.append(自身.计算成员行(成员项))
            子.append(div({
                'class':'members',
                'data-dsh-css':样式模块名,
                'data-workflow-part':'',
            },*成员子))
        属性={'class':'phase','data-dsh-css':样式模块名}
        if 披露项.打开:
            属性['data-open']='true'
        return div(属性,*子)

    def 计算成员钮(自身,成员项:成员,模式:object)->object:
        '能打开的成员。点击把父会话、子会话和模式交给工作区'
        名称=成员项.标签 if 成员项.标签!='' else '空成员名'

        def 点击_行(事件:object=None):
            '把这一行交给工作区'
            规格=读工作流运行规格(自身.属性)
            if 规格.打开会话 is not None:
                规格.打开会话({
                    'parentSessionId':规格.会话标识,
                    'childSessionId':成员项.子标识,
                    'mode':模式,
                })
        return button({
            'type':'button',
            'class':'memberButton',
            'data-dsh-css':样式模块名,
            'data-member-status':成员项.状态,
            'data-workflow-part':'',
            'aria-label':'打开 '+名称,
            '被点击时':点击_行,
        },*自身.成员内容(成员项))

    def 计算成员行(自身,成员项:成员)->object:
        '不能打开的成员。普通行不占 Tab 焦点'
        return div({
            'class':'memberRow',
            'data-dsh-css':样式模块名,
            'data-member-status':成员项.状态,
        },*自身.成员内容(成员项))

    def 成员内容(自身,成员项:成员)->tuple:
        '成员行的点、名称和状态'
        if 成员项.标签=='':
            名称='空成员名'
        else:
            名称=成员项.标签
        return (
            span({'class':'dotSlot','data-dsh-css':样式模块名},
                状态点标记(状态=点状态(成员项.状态))),
            span({
                'class':'memberLabelWrap',
                'data-dsh-css':样式模块名,
                'data-member-label-wrap':'',
            },span({
                'class':'memberLabel',
                'data-dsh-css':样式模块名,
                'data-member-label':'',
            },名称)),
            span({
                'class':'memberStatus',
                'data-dsh-css':样式模块名,
                'data-member-status-text':'',
            },状态词[成员项.状态]),
        )

    def 切换运行(自身,事件:object=None):
        '人手翻开或收起整次运行'
        if 自身.披露状态 is None:
            return
        运行=自身.披露状态[0]
        自身.披露状态=(
            替换(运行,打开=not 运行.打开),
            自身.披露状态[1],
        )
        自身.刷新()

    def 切换阶段(自身,阶段键:object):
        '人手翻开或收起一个阶段'
        if 自身.披露状态 is None:
            return
        阶段表=dict(自身.披露状态[1])
        if 阶段键 not in 阶段表:
            raise 工作流运行错误(f'缺少阶段披露状态：{阶段键}')
        阶段披露=阶段表[阶段键]
        阶段表[阶段键]=替换(阶段披露,打开=not 阶段披露.打开)
        自身.披露状态=(自身.披露状态[0],阶段表)
        自身.刷新()

    def 绑切换阶段(自身,阶段键:object)->可调用:
        '每一行阶段配一个只认自己键的回调'
        def 点击_阶段(事件:object=None):
            '翻开或收起这一个阶段'
            自身.切换阶段(阶段键)
        return 点击_阶段
