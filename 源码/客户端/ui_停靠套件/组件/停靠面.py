'''停靠表面：分割树与浮动窗外面的那一层，拥有拖拽与房间读数。

落点卡与插入记号按这一轮的落点长在描述里，只在落点变类时才换自己：
格子矩形是按下时量好的，手势期间不变。
分割条与浮动窗的拖动是连续量，直接改那几个节点的行内样式，不走描述。'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import div,span
lazy from ...ui_基础界面组件 import path
lazy from ...ui_基础界面组件 import 组件
lazy from ..引擎.约束 import 钳制尺寸,浮动默认尺寸,浮动最小尺寸,最小窗格份额
lazy from ..引擎.几何 import 含点,插入下标,落点浮动矩形,分割条尺寸,已过阈值,矩形区位
lazy from ..引擎.树 import 取分割,取窗格,浮动矩形,右上窗格标识
lazy from .测量 import 矩形自,窗格矩形表
lazy from .指针 import 使用手势
lazy from .窗格树 import 窗格树
lazy from .浮动层 import 浮动窗
lazy from .渲染 import 停靠变了,图形,路径,调意图,始终,所有样式,样式模块
if 仅类型检查:
    from pywebbridge import 元素,JavaScript对象
    from .测量 import 窗格读数

__all__=['停靠面']

份额容差=1e-9#两次份额差在这个量以内算没动。归一化记下的份额会在这个量级上漂
浮标识前缀='浮:'#浮动窗子组件的标识前缀，后面接窗格标识

面板框='M9.67272 0.522841C10.8339 0.522841 11.76 0.522714 12.4963 0.602493C13.2453 0.683657 13.8789 0.854248 14.4264 1.25197C14.7504 1.48739 15.0355 1.77247 15.2709 2.0965C15.6686 2.64394 15.8392 3.27758 15.9204 4.02655C16.0002 4.7629 16 5.68895 16 6.85014V9.14986C16 10.3111 16.0002 11.2371 15.9204 11.9735C15.8392 12.7224 15.6686 13.3561 15.2709 13.9035C15.0355 14.2275 14.7504 14.5126 14.4264 14.748C13.8789 15.1458 13.2453 15.3163 12.4963 15.3975C11.76 15.4773 10.8339 15.4772 9.67272 15.4772H6.3273C5.16611 15.4772 4.24006 15.4773 3.50371 15.3975C2.75474 15.3163 2.1211 15.1458 1.57366 14.748C1.24963 14.5126 0.964549 14.2275 0.729131 13.9035C0.331407 13.3561 0.160817 12.7224 0.0796529 11.9735C-0.000126137 11.2371 1.25338e-09 10.3111 1.25338e-09 9.14986V6.85014C1.25329e-09 5.68895 -0.000126137 4.7629 0.0796529 4.02655C0.160817 3.27758 0.331407 2.64394 0.729131 2.0965C0.964549 1.77247 1.24963 1.48739 1.57366 1.25197C2.1211 0.854248 2.75474 0.683657 3.50371 0.602493C4.24006 0.522714 5.16611 0.522841 6.3273 0.522841H9.67272Z'
区位填充=frozendict({
    'center':'M4.56 3.48H11.44A1.6 1.6 0 0 1 13.04 5.08V10.92A1.6 1.6 0 0 1 11.44 12.52H4.56A1.6 1.6 0 0 1 2.96 10.92V5.08A1.6 1.6 0 0 1 4.56 3.48Z',
    'left':'M4 0.523H8V15.477H4A4 4 0 0 1 0 11.477V4.523A4 4 0 0 1 4 0.523Z',
    'right':'M8 0.523H12A4 4 0 0 1 16 4.523V11.477A4 4 0 0 1 12 15.477H8Z',
    'top':'M0 8V4.523A4 4 0 0 1 4 0.523H12A4 4 0 0 1 16 4.523V8Z',
    'bottom':'M0 8H16V11.477A4 4 0 0 1 12 15.477H4A4 4 0 0 1 0 11.477Z',
})


@数据类(frozen=True)
class 表面落点:
    '指针落在条带的插入位，或窗格的边带'
    种类:str
    窗格标识:object
    下标:object=None
    投放区位:object=None


@数据类(frozen=True)
class 拖预览:
    '正在拖的标签和当前落点。没在拖时两样都空'
    拖标签:object=None
    落点:object=None


@数据类(frozen=True)
class 分割拖:
    '一次分割条拖动按下时的条、档、轴、起点、跨度和份额'
    分割标识:object
    下标:object
    分割轴向:str
    起点:object
    跨度:object
    份额:object


def 命中(窗格表:list,横:int|float,纵:int|float,能分:bool,投放模式:str)->表面落点|None:
    '指针在表面里的落点。边带只在这次切开被允许时才给出'
    for 窗格 in 窗格表:
        矩=窗格.矩形
        if not 含点(矩,横,纵):
            continue
        条=窗格.条带
        if 条 != None and 含点(条,横,纵):
            return 表面落点(种类='strip',窗格标识=窗格.标识,
                下标=插入下标(窗格.标签矩形,横))
        if 投放模式=='horizontal':
            if 能分 and 窗格.行可放:
                区='left' if 横<矩['x']+矩['width']/2 else 'right'
            else:
                区='center'
        else:
            区=矩形区位(矩,横,纵)
        if 区!='center':
            够=窗格.行可放 if 区 in ('left','right') else 窗格.列可放
            if not 能分 or not 够:
                return None
        return 表面落点(种类='zone',窗格标识=窗格.标识,投放区位=区)
    return None


def 同一落点(甲:表面落点|None,乙:表面落点|None)->bool:
    '两个落点是不是同一格同一类，条带还要同一插入位'
    if 甲 == None or 乙 == None:
        return 甲 == 乙
    if 甲.种类!=乙.种类 or 甲.窗格标识!=乙.窗格标识:
        return False
    if 甲.种类=='strip':
        return 甲.下标==乙.下标
    return 甲.投放区位==乙.投放区位


def 拖后份额(拖:分割拖,横:int|float,纵:int|float,下限:int|float)->list:
    '分割条拖到现在的钳制份额'
    if 拖.分割轴向=='row':
        移动=横-拖.起点
    else:
        移动=纵-拖.起点
    if 拖.跨度>0:
        增量=移动/拖.跨度
    else:
        增量=0
    return 钳制尺寸(分割条尺寸(拖.份额,拖.下标,增量),下限)


class 落点卡(div):
    '这一轮落点落在窗格边带上的卡片。位置与大小来自按下时量到的窗格矩形'
    def __init__(自身,矩:dict,区:str,说明:str):
        '边带比照上游的四成宽或四成高'
        if 区=='left':
            左,上,宽,高=矩['x'],矩['y'],矩['width']*0.4,矩['height']
        elif 区=='right':
            左,上,宽,高=矩['x']+矩['width']*0.6,矩['y'],矩['width']*0.4,矩['height']
        elif 区=='top':
            左,上,宽,高=矩['x'],矩['y'],矩['width'],矩['height']*0.4
        elif 区=='bottom':
            左,上,宽,高=矩['x'],矩['y']+矩['height']*0.6,矩['width'],矩['height']*0.4
        else:
            左,上,宽,高=矩['x'],矩['y'],矩['width'],矩['height']
        super().__init__({'class':'dockHint','data-dsh-css':样式模块,
            'data-dockkit-dock-zone':区,
            'data-dockkit-drop-active':'',
            'style':{'z-index':10,
                'left':f'{左}px','top':f'{上}px','width':f'{宽}px','height':f'{高}px'}},
            div({'class':'dockHintCard','data-dsh-css':样式模块},
                图形([
                    path({'d':面板框,'fill':'currentColor','fillRule':'evenodd','clipRule':'evenodd'}),
                    路径(区位填充[区],'currentColor'),
                ]),
                span({'class':'dockHintLabel','data-dsh-css':样式模块},说明),
            ),
        )


class 插入记号(div):
    '这一轮落点在条带上的插入竖线'
    def __init__(自身,条矩:dict,标签列:list,序:int):
        '序是插到第几枚标签之前，越过末尾就贴在最后一枚右边'
        if 序<len(标签列):
            横=标签列[序]['x']-2
        elif len(标签列)>0:
            末=标签列[len(标签列)-1]
            横=末['x']+末['width']+2
        else:
            横=条矩['x']
        super().__init__({'class':'slotCaret','data-dsh-css':样式模块,
            'style':{'left':f'{横}px','top':f'{条矩["y"]+4}px'}})


class 停靠面(组件):
    '分割树与浮动窗外面的那一层，拥有拖拽与房间读数'
    __样式表__=所有样式
    __监听事件__=(停靠变了,)#嵌入方的布局存储广播这条名字，本实例按它换整棵
    必需份额=('state','canSplit','intents','labels','renderTab')
    需要页面能力=True#手势要走页面能力在文档上听指针

    def __init__(自身,属性:dict):
        '只记份额、预览、手势与最近一次量到的房间'
        super().__init__(属性)
        自身.预览=拖预览()
        自身.手势=None
        自身.窗格表=[]
        自身.表面矩=None

    ################################ 子组件 ################################

    def 子组件(自身)->tuple:
        '里面那棵树，加上每块浮动窗各占一个坑'
        状态=自身.属性['state']
        回调=自身.组回调(状态)
        声明=[('树',窗格树,{
            'state':状态,
            'nodeId':状态['rootId'],
            'callbacks':回调,
        })]
        for 窗格标识 in 状态['floats']:
            声明.append((浮标识前缀+窗格标识,浮动窗,{
                'state':状态,
                'paneId':窗格标识,
                'callbacks':回调,
            }))
        return tuple(声明)

    ################################ 渲染 ################################

    def 渲染(自身)->元素:
        '表面框、树、浮动窗与这一轮的落点卡或插入记号'
        状态=自身.属性['state']
        子=[自身.取坑('树')]
        for 窗格标识 in 状态['floats']:
            子.append(自身.取坑(浮标识前缀+窗格标识))
        落点=自身.预览.落点
        窗格=None if 落点 == None else 自身.找窗格(落点.窗格标识)
        if 窗格 != None and 落点.种类=='zone':
            区=落点.投放区位
            子.append(落点卡(窗格.矩形,区,自身.属性['labels']['dropZone'][区]))
        elif 窗格 != None and 窗格.条带 != None:
            子.append(插入记号(窗格.条带,窗格.标签矩形,落点.下标))
        return div({
            'class':'surface',
            'data-dsh-css':样式模块,
            'data-dockkit-surface':'',
            'data-dockkit-drop-zones':自身.投放模式(),
        },*子)

    ################################ 读数与策略 ################################

    def 找窗格(自身,窗格标识:object)->窗格读数|None:
        '最近一次量到的那块窗格读数'
        for 窗格 in 自身.窗格表:
            if 窗格.标识==窗格标识:
                return 窗格
        return None

    def 投放模式(自身)->str:
        '没写时按四边'
        值=自身.属性.get('dropZones')
        if 值 is None:
            return 'edges'
        return 值

    def 下限(自身)->int|float:
        '没写时用套件自己的窗格份额'
        值=自身.属性.get('minPaneFraction')
        if 值 is None:
            return 最小窗格份额
        return 值

    def 分割阻断(自身,窗格标识:str)->str|None:
        '先看窗格额度，再看这一格自己的宽度。宽度读数来自最近一次按下'
        if not 自身.属性['canSplit']:
            return 'budget'
        窗格=自身.找窗格(窗格标识)
        if 窗格 == None or 窗格.行可放:
            return None
        return 'width'

    def 能加(自身)->可调用:
        '嵌入方没给时，每格都能加'
        给=自身.属性.get('canAddTab')
        if 给 is None:
            return 始终
        return 给

    def 能关(自身)->可调用:
        '嵌入方没给时，每张都能关'
        给=自身.属性.get('canCloseTab')
        if 给 is None:
            return 始终
        return 给

    ################################ 回调 ################################

    def 组回调(自身,状态:dict)->dict:
        '交给树、条带与浮动窗。每个回调都是这一份实例上的闭包'
        意图=自身.属性['intents']

        def 聚焦标签(标识:str):
            '聚焦这张标签'
            调意图(意图,'focusTab',标识)

        def 聚焦窗格(标识:str):
            '聚焦这块窗格'
            调意图(意图,'focusPane',标识)

        def 切开(标识:str):
            '切开这块窗格'
            调意图(意图,'splitPane',标识)

        def 加一张(标识:str):
            '在条带末尾加标签'
            调意图(意图,'addTab',标识)

        def 关掉(标识:str):
            '关掉这张标签'
            调意图(意图,'closeTab',标识)

        def 收回(窗格标识:str):
            '浮窗收回停靠树'
            调意图(意图,'unfloatPane',窗格标识)

        return {
            'onFocusTab':聚焦标签,
            'onFocusPane':聚焦窗格,
            'onSplitPane':切开,
            'onAddTab':加一张,
            'onCloseTab':关掉,
            'onUnfloatPane':收回,
            'onTabPressed':自身.按标签,
            'onDividerPressed':自身.按分割条,
            'onFloatGripPressed':自身.按浮动头,
            'onFloatResizePressed':自身.按浮动角,
            'splitBlock':自身.分割阻断,
            'hideSplitWhenBlocked':自身.属性.get('hideSplitWhenBlocked'),
            'canAddTab':自身.能加(),
            'canCloseTab':自身.能关(),
            'labels':自身.属性['labels'],
            'renderTab':自身.属性['renderTab'],
            'renderTabTitle':自身.属性.get('renderTabTitle'),
            'renderTabMenuItems':自身.属性.get('renderTabMenuItems'),
            'chromePaneId':右上窗格标识(状态),
            'chrome':自身.属性.get('chrome'),
        }

    ################################ 手势 ################################

    def 量房间(自身)->bool:
        '按下时量一次。手势期间结构不变，量到的读数够用到松手'
        根=自身.根
        if 根 == None:
            return False
        自身.表面矩=矩形自(根)
        自身.窗格表=窗格矩形表(根,自身.属性.get('hideSplitWhenBlocked') is True)
        报告=自身.属性.get('onRoom')
        if 报告 != None:
            读数={}
            for 窗格 in 自身.窗格表:
                读数[窗格.标识]={'row':窗格.行可放,'column':窗格.列可放}
            报告(读数)
        return True

    def 按标签(自身,标签标识:str,事件:JavaScript对象):
        '按下还不是拖。走过阈值才抬起标签并跟落点'
        if not 自身.量房间():
            return
        起横=事件.clientX
        起纵=事件.clientY
        拖着={'值':False}
        能分=自身.属性['canSplit']
        模式=自身.投放模式()

        def 移动(挪到:JavaScript对象):
            '过了阈值才算在拖。落点变类才换那两张记号'
            if not 拖着['值']:
                if not 已过阈值(起横,起纵,挪到.clientX,挪到.clientY):
                    return
                拖着['值']=True
            目标=命中(自身.窗格表,挪到.clientX,挪到.clientY,能分,模式)
            if 同一落点(目标,自身.预览.落点):
                return
            自身.预览=拖预览(拖标签=标签标识,落点=目标)
            自身.刷新()

        def 松开(放开:JavaScript对象):
            '没拖就什么都不报。拖出表面才浮出，落在空白上不算移动'
            if not 拖着['值']:
                自身.清预览()
                return
            目标=命中(自身.窗格表,放开.clientX,放开.clientY,能分,模式)
            表面矩=自身.表面矩
            自身.清预览()
            if 目标 == None:
                if 含点(表面矩,放开.clientX,放开.clientY):
                    return
                调意图(自身.属性['intents'],'floatTab',标签标识,
                    落点浮动矩形(放开.clientX,放开.clientY,浮动默认尺寸))
                return
            if 目标.种类=='strip':
                调意图(自身.属性['intents'],'placeTab',标签标识,目标.窗格标识,目标.下标)
            else:
                调意图(自身.属性['intents'],'dropTab',标签标识,目标.窗格标识,目标.投放区位)

        自身.确保手势()
        自身.手势['开始'](事件.pointerId,{'move':移动,'up':松开})

    def 按分割条(自身,分割标识:str,下标:int,事件:JavaScript对象):
        '分割条按下。松手时份额没变就不记'
        if not 自身.量房间():
            return
        分割=取分割(自身.属性['state'],分割标识)
        容器=事件.currentTarget.parentElement
        if 容器 == None:
            return
        盒=矩形自(容器)
        if 分割['axis']=='row':
            起点=事件.clientX
            跨度=盒['width']
        else:
            起点=事件.clientY
            跨度=盒['height']
        拖=分割拖(分割标识=分割标识,下标=下标,分割轴向=分割['axis'],
            起点=起点,跨度=跨度,份额=分割['sizes'])
        下限=自身.下限()

        def 移动(挪到:JavaScript对象):
            '只改这一层格子的样式，不动数据'
            自身.写分割预览(分割标识,拖后份额(拖,挪到.clientX,挪到.clientY,下限))

        def 松开(放开:JavaScript对象):
            '和按下时一样就不是缩放'
            份额=拖后份额(拖,放开.clientX,放开.clientY,下限)
            原来=拖.份额
            相同=len(份额)==len(原来)
            if 相同:
                for 序号,大小 in enumerate(份额):
                    if abs(大小-原来[序号])>=份额容差:
                        相同=False
            if 相同:
                自身.写分割预览(分割标识,原来)
                return
            调意图(自身.属性['intents'],'resizeSplit',分割标识,份额)

        自身.确保手势()
        自身.手势['开始'](事件.pointerId,{'move':移动,'up':松开})

    def 按浮动头(自身,窗格标识:str,事件:JavaScript对象):
        '页眉按下开始移动'
        自身.拖浮动('move',窗格标识,事件)

    def 按浮动角(自身,窗格标识:str,事件:JavaScript对象):
        '右下角按下开始缩放'
        自身.拖浮动('resize',窗格标识,事件)

    def 拖浮动(自身,模式:str,窗格标识:str,事件:JavaScript对象):
        '''页眉或角上的按下。没移动就不记一条。
        拖动过程直接改那一块浮动窗的行内样式：位置每帧都写回数据会重建整棵'''
        状态=自身.属性['state']
        起=dict(浮动矩形(取窗格(状态,窗格标识)))
        起横=事件.clientX
        起纵=事件.clientY
        挪过={'值':False}
        节点=自身.找节点('data-dockkit-float',窗格标识)

        def 移动(挪到:JavaScript对象):
            '预览跟着手指'
            挪过['值']=True
            if 节点 == None:
                return
            横=挪到.clientX-起横
            纵=挪到.clientY-起纵
            if 模式=='move':
                节点.style.left=f'{起["x"]+横}px'
                节点.style.top=f'{起["y"]+纵}px'
                return
            节点.style.width=f'{max(浮动最小尺寸["width"],起["width"]+横)}px'
            节点.style.height=f'{max(浮动最小尺寸["height"],起["height"]+纵)}px'

        def 松开(放开:JavaScript对象):
            '动了才记一条'
            if not 挪过['值']:
                return
            横=放开.clientX-起横
            纵=放开.clientY-起纵
            if 模式=='move':
                调意图(自身.属性['intents'],'moveFloat',窗格标识,起['x']+横,起['y']+纵)
                return
            调意图(自身.属性['intents'],'resizeFloat',窗格标识,{
                'width':max(浮动最小尺寸['width'],起['width']+横),
                'height':max(浮动最小尺寸['height'],起['height']+纵),
            })

        自身.确保手势()
        自身.手势['开始'](事件.pointerId,{'move':移动,'up':松开})

    def 确保手势(自身):
        '手势只建一次。复位闭包只清预览'
        if 自身.手势 != None:
            return

        def 复位():
            '手势结束，预览回到没有'
            自身.清预览()

        自身.手势=使用手势(自身.属性['页面能力'],复位)

    def 清预览(自身):
        '预览回到没有'
        if 自身.预览.落点 == None and 自身.预览.拖标签 == None:
            return
        自身.预览=拖预览()
        自身.刷新()

    ################################ 写页 ################################

    def 找节点(自身,属性名:str,属性值:object)->JavaScript对象|None:
        '按数据属性找这一层里的节点。只用来改手势期间的样式，不读业务数据'
        根=自身.根
        if 根 == None:
            return None
        for 节点 in list(根.查询全部元素(f'[{属性名}]')):
            if 节点.getAttribute(属性名)==属性值:
                return 节点
        return None

    def 写分割预览(自身,分割标识:str,份额:list):
        '拖分割条时先把格子撑开。松手后新份额从数据回到树上'
        根=自身.根
        if 根 == None:
            return
        for 格 in list(根.查询全部元素('[data-dockkit-cell]')):
            键=格.getAttribute('data-dockkit-cell')
            if not 键.startswith(分割标识+':'):
                continue
            序号=int(键.split(':',1)[1])
            if 序号<len(份额):
                格.style.flexGrow=str(份额[序号])

    def 拆除(自身):
        '卸掉手势，再走基类'
        if 自身.手势 != None:
            自身.手势['拆除']()
            自身.手势=None
        super().拆除()
