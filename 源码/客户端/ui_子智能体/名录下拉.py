'子智能体目录下拉：触发器与一棵以根会话为顶的目录树'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,span
lazy from pywebbridge.元素.SVG import svg
lazy from ..ui_基础界面组件 import 状态点标记
lazy from ..ui_基础界面组件 import path as 路径元素
lazy from ..ui_基础界面组件 import 摆位规格,锚名工具
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_会话 import 状态变了
lazy from .样式_子智能体报头谱系 import 样式模块,所有样式
lazy from .名录树行 import 线框图标,名录行,会话变了,会话列表变了
lazy from ...工具.线程调度 import 线程调度器#悬停定时走进程内定时堆
__all__=['名录下拉','会话变了','会话列表变了','状态变了']


@数据类(frozen=True)
class 名录本轮:
    '这一轮下拉要不要画、目录、摘要和触发器上的数字'
    可见:bool
    呈现:object
    摘要:object
    变体:object
    当前标识:object
    切换标题:object
    直接数:int
    运行数:int


下箭头路径='M4 6L7.29289 9.29289C7.68342 9.68342 8.31658 9.68342 8.70711 9.29289L12 6'


class 名录下拉(组件):
    '一个触发器加一棵以根会话为顶的目录树。开合、展开与目录都留在实例上'
    __样式表__=所有样式
    必需份额=('会话面','uiSession',
        'openChild','openChildAside','refreshProjection')
    __监听事件__=(会话列表变了,状态变了)

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '接上这一棵的开合与悬停定时'
        合并=dict(属性 or {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.打开=False
        自身.钉住=False
        自身.已展开=set()
        自身.目录表={}
        自身.锚名=锚名工具.新锚名('名录')
        自身.悬停开=None
        自身.悬停关=None

    def 编目录(自身,投影:object,摘要:object,uiSession:object)->dict:
        '把投影快照收成带运行态的目录表'
        #空投影直接交空表
        结果={}
        if not isinstance(投影,dict):
            return 结果
        for 标识,快照 in 投影.items():
            if not isinstance(快照,dict):
                continue
            值=快照.get('values') if isinstance(快照.get('values'),dict) else {}
            投影目录=值.get('subagentCatalog')
            态=快照.get('state')
            if 态=='idle':
                态='loading' if 投影目录 is None else 'ready'
            elif 态=='migration-required' and 投影目录 is not None:
                态='ready'

            #运行态优先看会话状态，否则看摘要
            条目表=[]
            for 条目 in 投影目录 or []:
                拷=dict(条目)
                状态行=uiSession.读状态(条目['id'])
                if isinstance(状态行,dict) and 'running' in 状态行 and 状态行['running'] is not None:
                    运行中=状态行['running']
                else:
                    行=摘要.get(条目['id']) if isinstance(摘要,dict) else None
                    运行中=行.get('running') if isinstance(行,dict) else None
                拷['activity']='running' if 运行中 is True else 'inactive'
                条目表.append(拷)
            结果[标识]={
                'state':态,
                'error':快照.get('error'),
                'entries':条目表,
            }
        return 结果

    def 读本轮(自身)->名录本轮:
        '读会话表与投影，算出这一轮画什么'
        #从会话表取出投影和摘要，并编成目录
        属性=自身.属性
        会话表=属性['会话面'].list.取快照()
        投影={}
        摘要={}
        if isinstance(会话表,dict):
            候选投影=会话表.get('projectionsBySession')
            if isinstance(候选投影,dict):
                投影=候选投影
            候选摘要=会话表.get('byId')
            if isinstance(候选摘要,dict):
                摘要=候选摘要
        自身.目录表=自身.编目录(投影,摘要,属性['uiSession'])
        根标识=属性['rootSessionId']
        目录=自身.目录表.get(根标识)
        变体=属性.get('variant')
        当前标识=属性.get('currentSessionId')

        #切换器标题优先用当前子会话的标签
        当前条目=None
        if 当前标识 is not None and isinstance(投影,dict):
            根投影=投影.get(根标识)
            值=根投影.get('values') if isinstance(根投影,dict) else None
            表=值.get('subagentCatalog') if isinstance(值,dict) else None
            if isinstance(表,list):
                for 条目 in 表:
                    if isinstance(条目,dict) and 条目.get('id')==当前标识:
                        当前条目=条目
                        break
        if 当前条目 is not None:
            切换标题=当前条目['label'] if 当前条目.get('label') is not None else 当前条目['id']
        else:
            切换标题=属性.get('displayTitle')

        #有错误或有条目才可见，切换器在加载时也可见
        直接=目录.get('entries') if isinstance(目录,dict) else []
        直接数=len(直接 or [])
        运行数=0
        for 条目 in 直接 or []:
            if 条目.get('activity')=='running':
                运行数+=1
        if 目录 is not None:
            呈现=目录
        elif 变体=='switcher':
            呈现={'entries':[],'state':'loading','error':None}
        else:
            呈现=None
        可见=呈现 is not None and (
            变体=='switcher' or 呈现.get('state')=='error' or len(呈现.get('entries') or [])>0
        )
        return 名录本轮(
            可见=可见,呈现=呈现,摘要=摘要,变体=变体,当前标识=当前标识,
            切换标题=切换标题,直接数=直接数,运行数=运行数,
        )

    def 触发描述(自身,本轮:名录本轮)->object:
        '触发器按钮。位置由根上的锚名给出，菜单按它定位'
        #切换器和计数各用一套类名和无障碍名
        变体=本轮.变体
        祖先切换=变体=='switcher' and 自身.属性.get('openTitle') is not None
        if 变体=='switcher':
            触发类='switcherTrigger ancestorSwitcherTrigger' if 祖先切换 else 'switcherTrigger'
            触发名='切换子智能体：'+str(本轮.切换标题)
        elif 本轮.运行数>0:
            触发类='trigger'
            触发名=str(本轮.运行数)+' 个子智能体，正在运行'
        else:
            触发类='trigger'
            触发名=str(本轮.直接数)+' 个子智能体'
        题文='' if 本轮.切换标题 is None else str(本轮.切换标题)
        触发性={
            'type':'button',
            'class':触发类,
            'data-dsh-css':样式模块,
            'aria-haspopup':'tree',
            'aria-expanded':'true' if 自身.打开 else 'false',
            'aria-label':触发名,
            '被点击时':自身.点击_触发按钮,
            '键按下时':自身.触发按键,
            '鼠标进入时':自身.安排悬停开,
            '鼠标离开时':自身.安排悬停关,
        }

        #切换器放标题和双箭头，计数放状态点、数量和下箭头
        触发子=[]
        if 变体=='switcher':
            触发子.append(span({
                'class':'switcherTitle',
                'data-dsh-css':样式模块,
            },题文))
            划=[路径元素({'d':路径,'stroke':'currentColor','strokeWidth':'1.5'}) for 路径 in (
                'M5.99951 12.7L8.95546 14.9478C9.40011 15.2859 9.62244 15.455 9.87526 15.488C9.95774 15.4988 10.0413 15.4988 10.1238 15.488C10.3766 15.455 10.5989 15.2859 11.0436 14.9478L13.9995 12.7',
                'M13.9995 7.7417L11.0436 5.49387C10.5989 5.15574 10.3766 4.98668 10.1238 4.95362C10.0413 4.94283 9.95775 4.94283 9.87527 4.95362C9.62245 4.98668 9.40012 5.15574 8.95547 5.49387L5.99952 7.7417',
            )]
            触发子.append(svg({
                'width':'16','height':'16','viewBox':'0 0 20 20','fill':'none','aria-hidden':'true',
            },*划))
        else:
            if 本轮.运行数>0:
                触发子.append(span({
                    'class':'activitySlot',
                    'data-dsh-css':样式模块,
                },状态点标记(状态='ongoing')))
            触发子.append(span({
                'class':'count',
                'data-dsh-css':样式模块,
            },str(本轮.直接数)+' 个子智能体'))
            触发子.append(线框图标(
                (下箭头路径,),
                'triggerOpen' if 自身.打开 else None,
                14,
            ))
        return button(触发性,*触发子,样式={'锚点名称':自身.锚名})

    def 子组件(自身)->tuple:
        '打开时把目录树挂成子组件'
        本轮=自身.读本轮()
        自身.本轮=本轮
        if 本轮.可见 is not True or 自身.打开 is not True:
            return ()
        属性=自身.属性
        return (('树',名录行,{
            'parentSessionId':属性['rootSessionId'],
            'currentSessionId':本轮.当前标识,
            'catalog':本轮.呈现,
            'catalogs':自身.目录表,
            'summaries':本轮.摘要,
            'expanded':自身.已展开,
            'level':1,
            'openChild':属性['openChild'],
            'openChildAside':属性['openChildAside'],
            'refreshProjection':属性['refreshProjection'],
            'toggleBranch':自身.切换枝,
            'closeCatalog':自身.关闭目录,
        }),)

    def 渲染(自身)->object:
        '没有子会话证据就不画。打开时把目录树摆进同一棵树'
        本轮=自身.读本轮()
        自身.本轮=本轮
        变体=自身.属性.get('variant')
        根类='root switcherRoot' if 变体=='switcher' else 'root'
        if 本轮.可见 is not True:
            return span({'style':'display:contents'})
        子=[自身.触发描述(本轮)]
        树=自身.取坑('树')
        if 树 is not None:
            样式表=摆位规格(锚点侧='bottom',对齐='start',间隙=5,边距=16).定位样式(自身.锚名)
            子.append(div({'class':'menu','data-dsh-css':样式模块},树,样式=样式表))
        return div({'class':根类,'data-dsh-css':样式模块},*子)

    def 取消悬停开(自身):
        '取消即将打开的悬停'
        定时=自身.悬停开
        if 定时 is None:
            return
        自身.悬停开=None
        定时()

    def 取消悬停关(自身):
        '取消即将关闭的悬停'
        定时=自身.悬停关
        if 定时 is None:
            return
        自身.悬停关=None
        定时()

    def 安排悬停开(自身,_事件:object=None):
        '指针停在触发器上 150 毫秒后打开'
        自身.取消悬停开()
        自身.取消悬停关()
        if 自身.打开:
            return

        def 到时():
            '到点打开'
            自身.悬停开=None
            自身.改开合(True)
        自身.悬停开=线程调度器.排期(150,到时)

    def 安排悬停关(自身,_事件:object=None):
        '指针离开 120 毫秒后关闭。钉住的菜单不关'
        自身.取消悬停开()
        自身.取消悬停关()
        if 自身.钉住:
            return

        def 到时():
            '到点关闭'
            自身.悬停关=None
            自身.改开合(False)
        自身.悬停关=线程调度器.排期(120,到时)

    def 改开合(自身,下一:object):
        '打开或关闭。关闭时清空展开'
        自身.取消悬停开()
        自身.取消悬停关()
        if 下一:
            自身.打开=True
        else:
            自身.钉住=False
            自身.打开=False
            自身.已展开=set()
        自身.刷新()

    def 关闭目录(自身):
        '从行里关掉整棵菜单'
        自身.改开合(False)

    def 切换枝(自身,子标识:object):
        '已展开则连同下级一起收起，否则展开并刷新该会话投影'
        if 子标识 in 自身.已展开:
            关闭=set()

            def 访问(父标识:object):
                '收起这一枝里已经展开的会话'
                if 父标识 in 关闭 or 父标识 not in 自身.已展开:
                    return
                关闭.add(父标识)
                枝=自身.目录表.get(父标识)
                条目表=枝.get('entries') if isinstance(枝,dict) else []
                for 条目项 in 条目表 or []:
                    访问(条目项['id'])
            访问(子标识)
            自身.已展开=set(标识 for 标识 in 自身.已展开 if 标识 not in 关闭)
            自身.刷新()
            return
        自身.已展开.add(子标识)
        自身.属性['refreshProjection'](子标识)
        自身.刷新()

    def 点击_触发按钮(自身,_事件:object=None):
        '没有打开标题时钉住菜单。有标题时点击标题并收起菜单'
        if 'openTitle' not in 自身.属性 or 自身.属性['openTitle'] is None:
            自身.取消悬停开()
            自身.取消悬停关()
            自身.钉住=True
            if not 自身.打开:
                自身.改开合(True)
            return
        自身.取消悬停开()
        if 自身.打开:
            自身.改开合(False)
        自身.属性['openTitle']()

    def 触发按键(自身,事件:object):
        '向下打开，Escape 关闭'
        if 事件.key=='ArrowDown':
            事件.preventDefault()
            if not 自身.打开:
                自身.改开合(True)
            return
        if 事件.key=='Escape' and 自身.打开:
            事件.preventDefault()
            自身.改开合(False)

    def 拆除(自身):
        '停悬停，再走基类'
        自身.取消悬停开()
        自身.取消悬停关()
        super().拆除()
