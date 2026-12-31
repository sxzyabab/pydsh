'聊天组席组件。过程组：显示策略只改可见性，不改成员的父节点'
from __future__ import annotations
lazy import time as 时间模块
lazy from pywebbridge.元素 import button,div,span
lazy from .....工具.线程调度 import 线程调度器#标题稳定走进程内定时堆
lazy from ....ui_基础界面组件 import 图标,具名图标,描边图标集
lazy from ....ui_基础界面组件 import 组件
lazy from ....ui_基础界面组件 import 闪烁文字
lazy from ....ui_基础界面组件 import 文字闪烁所有样式 as 闪烁样式
lazy from .步骤过程 import 步骤摘要读取
lazy from ..视图与流程.渲染条目 import 渲染条目读取,聊天变了,会话变了,投影变了
lazy from .聊天节点席 import 聊天节点席
lazy from ..样式_聊天组席 import 样式模块,所有样式 as 组席样式
lazy from .组席规格 import (
    组席标题比较,
    组头规格,
    组席规格读取,
    标题最短毫秒,
    活动图标,
    进行标签,
    准备标签,
)

__all__=['聊天组席','所有样式']

所有样式=[*组席样式,*闪烁样式]


class 聊天组席(组件):
    '过程组。显示策略只改可见性，不改成员的父节点'
    __样式表__=所有样式
    __监听事件__=(聊天变了,会话变了,投影变了)#成员与组数据都从这几份快照现读

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '份额只归一一次，标题稳定与定时留到实例上'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.打开=False
        自身.显示标题=None
        自身.显示于=0
        自身.定时=None

    def 子组件(自身)->tuple:
        '成员各占一个键。标识用渲染位置身份，成员增删由渲染器对账'
        规格=组席规格读取.读组席规格(自身.属性)
        基=自身.席属性()
        声明=[]
        for 员 in 规格.成员:
            if type(员) is not dict:
                continue
            if 'kind' not in 员 or 'key' not in 员:
                continue
            席属性=dict(基)
            席属性['nodeKey']=员.get('key')
            if 'groupPart' in 员 and 员['groupPart'] is not None:
                席属性['groupPart']=员['groupPart']
            声明.append((渲染条目读取.聊天渲染键(员),聊天节点席,席属性))
        return tuple(声明)

    def 席属性(自身)->dict:
        '成员席共用的份额。父级那份 parent 不进份额'
        属性=dict(自身.属性)
        if 'parent' in 属性:
            del 属性['parent']
        return 属性

    def 渲染(自身)->object:
        '成组时画头，成员始终留在内容里'
        规格=组席规格读取.读组席规格(自身.属性)
        属性={
            'class':'root',
            'data-dsh-css':样式模块,
            'data-step-process':'',
            'data-chat-group-key':'',
            'data-chat-flow-key':'',
            'data-chat-anchor-key':'',
        }
        if len(规格.成员)==0:
            属性['hidden']=True
        if 规格.外层已经收起:
            #外层过程收起时整组离场；until-found 让页内查找还能命中
            属性['hidden']='until-found'
        if type(规格.数据) is dict and 'turn' in 规格.数据:
            if 规格.数据['turn'] is not None:
                属性['data-chat-turn']=''
        if 规格.成组 and not 自身.打开:
            属性['data-chat-paging-anchor']=''
        if not 规格.成组:
            属性['data-group-expanded-mode']='true'
        内容子=[]
        for 员 in 规格.成员:
            if type(员) is not dict:
                continue
            if 'kind' not in 员 or 'key' not in 员:
                continue
            坑=自身.取坑(渲染条目读取.聊天渲染键(员))
            if 坑 != None:
                内容子.append(坑)
        内容=div({
            'class':'content',
            'data-dsh-css':样式模块,
            'data-step-process-content':'',
            'data-chat-flow':'',
        },*内容子)
        封顶=规格.成组 and (not 规格.推迟完成 or 自身.打开)
        类名='body' if 封顶 else 'body expandedBody'
        体号='group-body-'+str(id(自身))
        体属性={
            'id':体号,
            'class':类名,
            'data-dsh-css':样式模块,
            'data-step-process-body':'',
        }
        return div(属性,div({
            'class':'header',
            'data-dsh-css':样式模块,
            'data-step-process-header':'',
        },*自身.计算头(体号,规格)),div(体属性,内容))

    def 计算头(自身,体号:str,规格:组席规格)->list:
        '闭合用计数标题。进行中用稳定的活动标题'
        数据=规格.数据
        if type(数据) is not dict:
            return []
        头=自身.头规格(规格)
        #图标按活动取，缺了用 sparkle；箭头跟着这一轮开合
        图标名=活动图标.get(头.活动,'sparkle-16')
        前导子=[span({
            'class':'activityIcon',
            'data-dsh-css':样式模块,
            'data-step-process-icon':'',
            'aria-hidden':'true',
        },图标(图标名))]
        箭头=具名图标.上chevron14({}) if 自身.打开 else 描边图标集.下箭头({})
        前导子.append(span({
            'class':'chevron',
            'data-dsh-css':样式模块,
            'data-step-process-chevron':'',
            'aria-hidden':'true',
        },箭头))
        前导=span({
            'class':'leading',
            'data-dsh-css':样式模块,
            'aria-hidden':'true',
        },*前导子)
        题=闪烁文字(头.标题,头.闪烁,'label')
        #标题按钮控制正文，展开状态写在 aria-expanded
        钮=button({
            'type':'button',
            'class':'title',
            'data-dsh-css':样式模块,
            'aria-expanded':'true' if 自身.打开 else 'false',
            'aria-controls':体号,
            '被点击时':自身.切换,
        },前导,题)
        return [钮]

    def 头规格(自身,规格:组席规格)->组头规格:
        '从头数据算标题，并在活动时稳定 150 毫秒'
        数据=规格.数据
        摘要=数据['summary'] if 'summary' in 数据 and type(数据['summary']) is dict else {}
        原活=摘要.get('running')
        原本=原活 if type(原活) is str and 原活!='' else 'thinking'
        原详=摘要.get('runningDetail','')
        想要={
            'activity':原本,
            'detail':原详 if type(原详) is str else '',
            'preparing':摘要.get('preparing',False),
        }
        关闭=bool(数据.get('closed'))
        活=自身.稳定标题(想要,not 关闭)
        #已关闭时用前几类计数拼标题，活动取第一项
        if 关闭:
            标签=步骤摘要读取.过程标题(摘要)
            细节=''
            活动='thinking'
            if 'counts' in 摘要 and type(摘要['counts']) is list:
                计数=摘要['counts']
                if len(计数)>0 and type(计数[0]) is dict and 'kind' in 计数[0]:
                    活动=计数[0]['kind']
        #准备态换成准备文案，详细档才附上运行细节
        else:
            活动名=活['activity']
            if 活['preparing']:
                if 活动名=='thinking':
                    活动名='tools'
                标签=准备标签[活动名] if 活动名 in 准备标签 else '正在调用工具'
            else:
                标签=进行标签[活动名] if 活动名 in 进行标签 else '正在分析请求'
            详细=False
            if 规格.策略 is not None:
                政策=规格.策略.读快照()
                详细=政策.实时过程细节
            细节=活['detail'] if 详细 and type(活['detail']) is str else ''
            活动=活动名
        标题=标签 if 细节=='' else 标签+' · '+细节
        return 组头规格(
            标题=标题,
            活动=活动 if type(活动) is str else 'thinking',
            闪烁=not 关闭,
        )

    def 稳定标题(自身,想要:dict,活动:bool)->dict:
        '活动标题至少停 150 毫秒，避免闪'
        if not 活动:
            自身.显示标题=想要
            return 想要
        if 自身.显示标题 is None or 组席标题比较.同一标题(自身.显示标题,想要):
            if 自身.显示标题 is None:
                自身.显示标题=想要
                自身.显示于=int(时间模块.time()*1000)
            return 自身.显示标题
        剩余=标题最短毫秒-(int(时间模块.time()*1000)-自身.显示于)
        if 剩余<=0:
            自身.显示标题=想要
            自身.显示于=int(时间模块.time()*1000)
            return 想要
        if 自身.定时 is None:
            def 提交():
                '到点后换成最新标题'
                自身.定时=None
                自身.显示标题=想要
                自身.显示于=int(时间模块.time()*1000)
                自身.刷新()

            自身.定时=线程调度器.排期(剩余,提交)
        return 自身.显示标题

    def 切换(自身,事件:object=None):
        '打开时按闭合与否到顶或底'
        自身.打开=not 自身.打开
        自身.刷新()

    def 拆除(自身):
        '撤掉标题稳定的定时'
        定时=自身.定时
        自身.定时=None
        if 定时 is not None:
            定时()
        super().拆除()
