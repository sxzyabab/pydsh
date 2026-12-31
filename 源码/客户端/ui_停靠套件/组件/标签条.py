'标签条：标签、槽、加号、分割钮、嵌入方铬与次键菜单'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_基础界面组件 import 图标
lazy from .标签标题 import 标签标题
lazy from .标签菜单 import 标签菜单,菜单遮罩,收条目
lazy from .渲染 import 停靠变了,图形,路径,类名,提示球,所有样式,样式模块
if 仅类型检查:
    from pywebbridge import 元素,JavaScript对象

__all__=['标签条','加号锚名','分割锚名']

菜单锚前缀='--dsh-dockkit-menu-'#菜单贴住标签的锚名，按标签标识区分，同一页不能重名
关闭锚前缀='--dsh-dockkit-close-'#关闭说明贴住关闭钮的锚名，同样按标签标识区分
加号锚前缀='--dsh-dockkit-add-'#加号说明贴在按钮下面，锚名按窗格标识区分
分割锚前缀='--dsh-dockkit-split-'


def 加号锚名(窗格标识:str)->str:
    '这一格加号的 CSS 锚名'
    return 加号锚前缀+窗格标识


def 分割锚名(窗格标识:str)->str:
    '这一格分割钮的 CSS 锚名'
    return 分割锚前缀+窗格标识


@数据类(frozen=True)
class 标签规格:
    '一枚标签这一轮要显示的全部东西。动作表由条带现造，键是 按下、关闭按下、点击、按键、次键、关闭'
    标识:str
    标题:object
    选定:bool
    安静:bool
    可关:bool
    关闭禁用:bool
    标签表:dict
    动作:dict


class 标签(div):
    '标签本体。可关时右端多一颗关闭钮，不能关时整枚画成安静态'
    def __init__(自身,规格:标签规格):
        子=[标签标题(规格.标题,None)]
        if 规格.可关:
            锚名=关闭锚前缀+规格.标识
            子.append(div({'class':'dockTipHost','data-dsh-css':样式模块},
                button({
                    'type':'button',
                    'class':'tabClose',
                    'data-dsh-css':样式模块,
                    'aria-label':规格.标签表['closeTab'],
                    'aria-keyshortcuts':规格.标签表.get('closeTabShortcut'),
                    'data-dockkit-tab-close':规格.标识,
                    'disabled':规格.关闭禁用,
                    'style':{'anchor-name':锚名},
                    '指针按下时':规格.动作['关闭按下'],
                    '被点击时':规格.动作['关闭'],
                },图标('close-fill-14',{'size':14})),
                提示球(锚名,规格.标签表['closeTab'],规格.标签表.get('closeTabKeys')),
            ))
        super().__init__({
            'role':'tab',
            'class':类名('tab',规格.选定 and 'tabActive',规格.安静 and 'tabQuiet'),
            'data-dsh-css':样式模块,
            'data-dockkit-tab':规格.标识,
            'data-dockkit-tab-quiet':'' if 规格.安静 else None,
            'aria-selected':'true' if 规格.选定 else 'false',
            'tabIndex':0 if 规格.选定 else -1,
            'style':{'anchor-name':菜单锚前缀+规格.标识},
            '指针按下时':规格.动作['按下'],
            '被点击时':规格.动作['点击'],
            '键按下时':规格.动作['按键'],
            '上下文菜单时':规格.动作['次键'],
        },*子)


class 加号按钮(div):
    '条带末尾的加号，说明句贴在自己下面。按下不冒泡，免得变成窗格聚焦'
    def __init__(自身,窗格标识:str,标签表:dict,点击:可调用):
        '锚名按窗格标识定，说明就是加标签的文案'
        锚名=加号锚名(窗格标识)
        super().__init__({'class':'dockTipHost','data-dsh-css':样式模块},
            button({
                'type':'button',
                'class':'addTab',
                'data-dsh-css':样式模块,
                'aria-label':标签表['addTab'],
                'data-dockkit-add-tab':窗格标识,
                'style':{'anchor-name':锚名},
                '被点击时':点击,
            },图标('plus-16',{'size':14})),
            提示球(锚名,标签表['addTab']))


class 分割按钮(div):
    '条带末尾的分割钮。被挡住时画成禁用并写明原因'
    def __init__(自身,窗格标识:str,标签表:dict,阻断:str|None,点击:可调用):
        '阻断为额度不足或宽度不够时画成禁用，缺席表示这一格能切'
        锚名=分割锚名(窗格标识)
        if 阻断=='budget':
            说明=标签表['splitPaneDisabled']
        elif 阻断=='width':
            说明=标签表['splitPaneNarrow']
        else:
            说明=标签表['splitPane']
        钮属性={
            'type':'button',
            'class':'iconButton',
            'data-dsh-css':样式模块,
            'aria-label':标签表['splitPane'],
            'data-dockkit-split-button':窗格标识,
            'style':{'anchor-name':锚名},
            '被点击时':点击,
        }
        if 阻断 != None:
            钮属性['disabled']=''
            钮属性['data-dockkit-split-blocked']=阻断
        快捷=标签表.get('splitPaneShortcut')
        if 快捷:
            钮属性['aria-keyshortcuts']=快捷
        super().__init__({'class':'dockTipHost','data-dsh-css':样式模块},
            button(钮属性,图形([
                路径('M13.5 1.5H2.5C1.94772 1.5 1.5 1.94772 1.5 2.5V13.5C1.5 14.0523 1.94772 14.5 2.5 14.5H13.5C14.0523 14.5 14.5 14.0523 14.5 13.5V2.5C14.5 1.94772 14.0523 1.5 13.5 1.5Z'),
                路径('M8 1.5V14.5'),
            ])),
            提示球(锚名,说明,标签表.get('splitPaneKeys')))


class 标签条(组件):
    '一条条带。菜单开在哪个标签上是实例上唯一的跨轮状态'
    __样式表__=所有样式
    __监听事件__=(停靠变了,)#布局快照变了就换这一条；菜单开合同样走一次自己的刷新

    def __init__(自身,属性:dict):
        '只记份额与开着的菜单'
        super().__init__(属性)
        自身.菜单标签=None

    def 渲染(自身)->元素:
        '标签按这一轮的标签序长出来，右端是加号、填充、分割与嵌入方铬'
        状态=自身.属性['state']
        窗格=自身.属性['pane']
        回调=自身.属性['callbacks']
        标签序=list(窗格['tabs'])
        #标签按这一轮的顺序长出来，两张之间留一条槽
        子=[]
        for 序号,标识 in enumerate(标签序):
            if 序号>0:
                子.append(div({'class':'slot','data-dsh-css':样式模块}))
            标签数据=状态['tabs'][标识]
            可关=回调['canCloseTab'](标识)
            内容=标签数据['title']
            绘标题=回调.get('renderTabTitle')
            if 绘标题 != None:
                绘=绘标题(标签数据)
                if 绘 != None:
                    内容=绘
            子.append(标签(标签规格(
                标识=标识,
                标题=内容,
                选定=窗格['activeTabId']==标识,
                安静=(not 可关) and len(标签序)==1,
                可关=可关,
                关闭禁用=自身.菜单标签 != None,
                标签表=回调['labels'],
                动作=自身.计算标签动作(状态,窗格,标识,回调),
            )))
        #加号、分割和铬接在标签列后面，菜单开着再叠遮罩
        条子=[div({'class':'stripTabs','data-dsh-css':样式模块,'role':'presentation',
            'data-dockkit-strip-tabs':窗格['id']},*子)]
        if 回调['canAddTab'](窗格['id']) is True:
            点加号=自身.加号点击(窗格['id'])
            条子.append(加号按钮(窗格['id'],回调['labels'],点加号))
        条子.append(div({'class':'stripFill','data-dsh-css':样式模块,
            'data-dockkit-strip-fill':''}))
        阻断=回调['splitBlock'](窗格['id'])
        藏起分割=阻断 != None and 回调.get('hideSplitWhenBlocked')
        if not 藏起分割:
            点分割=自身.分割点击(窗格['id'])
            条子.append(分割按钮(窗格['id'],回调['labels'],阻断,点分割))
        铬=回调.get('chrome')
        if 铬 != None and 回调.get('chromePaneId')==窗格['id']:
            条子.append(div({'class':'stripChrome','data-dsh-css':样式模块},铬))
        菜单=自身.组装菜单件(状态,回调,标签序)
        if 菜单 != None:
            条子.append(菜单遮罩(自身.关菜单))
            条子.append(菜单)
        return div({
            'class':'tabStrip',
            'data-dsh-css':样式模块,
            'role':'tablist',
            'data-dockkit-strip':窗格['id'],
            'data-window-drag':'' if len(状态['floats'])==0 else None,
        },*条子)

    def 计算标签动作(自身,状态:dict,窗格:dict,标识:str,回调:dict)->dict:
        '一枚标签这一轮的回调。方向键换选中，回车与空格才聚焦'
        窗格标识=窗格['id']

        def 按下(事件:JavaScript对象):
            '主按是拖拽的起点，次键留给菜单'
            if 事件.button==2:
                return
            事件.stopPropagation()
            回调['onTabPressed'](标识,事件)

        def 激活():
            '已经是活动窗格里的当前标签就什么都不做'
            if 状态['activePaneId']==窗格标识 and 窗格['activeTabId']==标识:
                return
            回调['onFocusTab'](标识)

        def 点击_标签(事件:JavaScript对象):
            '松开在标签上才聚焦。拖到别处不会点到这里'
            事件.stopPropagation()
            激活()

        def 按键(事件:JavaScript对象):
            '方向键与首尾键换选中。回车和空格也选中'
            if 事件.target is not 事件.currentTarget:
                return
            if (事件.altKey or 事件.ctrlKey or 事件.metaKey or 事件.shiftKey
                    or getattr(事件,'isComposing',False)):
                return
            序=窗格['tabs']
            个数=len(序)
            位=序.index(标识)
            键=事件.key
            if 键=='ArrowLeft':
                事件.preventDefault()
                回调['onFocusTab'](序[(位-1+个数)%个数])
                return
            if 键=='ArrowRight':
                事件.preventDefault()
                回调['onFocusTab'](序[(位+1)%个数])
                return
            if 键=='Home':
                事件.preventDefault()
                回调['onFocusTab'](序[0])
                return
            if 键=='End':
                事件.preventDefault()
                回调['onFocusTab'](序[个数-1])
                return
            if 键=='Enter' or 键==' ':
                事件.preventDefault()
                激活()

        def 次键(事件:JavaScript对象):
            '次键打开或关掉这张的菜单'
            事件.preventDefault()
            自身.菜单标签=None if 自身.菜单标签==标识 else 标识
            自身.刷新()

        def 关闭按下(事件:JavaScript对象):
            '关闭钮自己的按下不能变成拖拽'
            事件.stopPropagation()

        def 关闭(事件:JavaScript对象):
            '关闭钮'
            事件.stopPropagation()
            回调['onCloseTab'](标识)

        return {'按下':按下,'关闭按下':关闭按下,'点击':点击_标签,'按键':按键,
            '次键':次键,'关闭':关闭}

    def 加号点击(自身,窗格标识:str)->可调用:
        '加号这一轮的处理函数。按下不冒泡，免得变成窗格聚焦'
        def 点击(事件:JavaScript对象):
            '条带末尾的加号'
            事件.stopPropagation()
            自身.属性['callbacks']['onAddTab'](窗格标识)
        return 点击

    def 分割点击(自身,窗格标识:str)->可调用:
        '分割钮这一轮的处理函数'
        def 点击(事件:JavaScript对象):
            '切开这块窗格'
            事件.stopPropagation()
            自身.属性['callbacks']['onSplitPane'](窗格标识)
        return 点击

    def 组装菜单件(自身,状态:dict,回调:dict,标签序:list)->标签菜单|None:
        '菜单只贴在它那张标签下面。同一时刻一条条带只有一份'
        标识=自身.菜单标签
        if 标识 == None or 标识 not in 标签序:
            return None
        可关=回调['canCloseTab'](标识)
        附加=None
        绘=回调.get('renderTabMenuItems')
        if 绘 != None:
            附加=绘(状态['tabs'][标识],自身.关菜单)
        if (not 可关) and len(收条目(附加))==0:
            return None
        return 标签菜单(菜单锚前缀+标识,回调['labels'],可关,附加,自身.关菜单关闭)

    def 关菜单(自身):
        '菜单自己关掉'
        自身.菜单标签=None
        自身.刷新()

    def 关菜单关闭(自身):
        '菜单里的关闭项：先关菜单，再交关闭意图'
        标识=自身.菜单标签
        自身.菜单标签=None
        自身.刷新()
        if 标识 != None:
            自身.属性['callbacks']['onCloseTab'](标识)
