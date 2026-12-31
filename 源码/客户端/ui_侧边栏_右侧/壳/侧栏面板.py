'面板盒子和里面的停靠面'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div
lazy from ...ui_停靠套件 import 可分割
lazy from ...ui_停靠套件 import 停靠窗格标识列表
lazy from ...ui_停靠套件 import 查找窗格内容标签
lazy from ...ui_停靠套件 import 停靠面
lazy from ...ui_基础界面组件 import 组件
lazy from ..约定.种子 import 向导种类,页面地址
lazy from ..约定.槽位 import 席名右侧签正文,席名右侧签标题,席名右侧签菜单项
lazy from ..状态.存储 import 右栏表面
lazy from .标签槽 import 标签槽
lazy from .样式_右侧侧栏 import 样式模块,所有样式
if 仅类型检查:
    from ..状态.存储 import 右侧侧栏存储,右栏状态

__all__=[
    '侧栏面板','停靠意图','面板规格','读面板规格','呈现值','样式模块','所有样式',
]


@数据类(frozen=True)
class 右栏呈现:
    '右栏对帧占位：是否显示、是否跟轨道、是否全屏'
    显示:bool
    轨道:bool
    全屏:bool


def 呈现值(活动:bool,表面:右栏表面|None,自动全屏:bool)->右栏呈现:
    '右栏对帧的呈现。读面板规格与服务层的报告共用这一套推导，保证两边一致'
    全屏=自动全屏 is True
    if 表面 is not None and 表面.布局['mode']=='fullscreen':
        全屏=True
    显示=活动 is True and 表面 is not None and 表面.布局['expanded'] is True
    return 右栏呈现(显示=显示,轨道=显示 and not 全屏,全屏=全屏)


@数据类(frozen=True)
class 面板规格:
    '一个会话右栏这一轮的全部输入，渲染只读这些字段。表面缺席表示还没有面板，有表面时存储必须在。'
    会话标识:object=None
    表面:右栏表面|None=None
    活动:bool=False
    宽度:object=None
    快捷:tuple=()
    存储:object=None
    快捷键:object=None
    标签表:object=None
    打开标签:object=None
    关闭标签:object=None
    分栏:object=None
    切换全屏:object=None
    报告房间:object=None
    同步呈现:object=None
    报自动全屏:object=None
    渲染槽:object=None
    标签域:object=None
    出现次:object=None
    保留标签:object=None
    自动全屏:bool=False
    全屏:bool=False
    显示:bool=False
    轨道:bool=False


def 读面板规格(属性:object)->面板规格:
    '渲染前把外部份额读成规格。autoFullscreen 由帧按断点给出且只有 True 才算，快捷键不是 list 或 tuple 就抛。'
    # 不是 dict 就拒绝；有存储和会话才取表面
    if type(属性) is not dict:
        raise TypeError('右栏席份额必须是 dict')
    会话标识=属性.get('会话标识')
    存储=属性.get('存储')
    表面=None
    if 存储 is not None and 会话标识 is not None:
        def 取表面(状态:右栏状态)->右栏表面|None:
            '存储快照里这一会话的表面'
            return 状态.按会话.get(会话标识)

        表面=取表面(属性['右栏存储'].读快照())
    活动=属性.get('active') is True
    宽=属性.get('width')
    # 快捷键目录必须是 list 或 tuple
    快捷=()
    读到=属性['快捷键'].读目录()
    if type(读到) not in (list,tuple):
        raise TypeError('快捷键读取必须交出 list 或 tuple')
    快捷=tuple(读到)
    # 呈现与其余回调一起收成规格
    自动全屏=属性.get('autoFullscreen') is True
    呈现=呈现值(活动,表面,自动全屏)
    return 面板规格(
        会话标识=会话标识,
        表面=表面,
        活动=活动,
        宽度=宽,
        快捷=快捷,
        存储=存储,
        快捷键=属性['快捷键'],
        标签表=属性['标签表'],
        打开标签=属性.get('openTab'),
        关闭标签=属性.get('closeTab'),
        分栏=属性.get('splitPane'),
        切换全屏=属性.get('toggleFullscreen'),
        报告房间=属性.get('measureRoom'),
        同步呈现=属性.get('syncPresentation'),
        报自动全屏=属性.get('reportAutoFullscreen'),
        渲染槽=属性.get('renderSlot'),
        标签域=属性.get('标签域'),
        出现次=属性.get('occurrence'),
        保留标签=属性.get('retainTab'),
        自动全屏=自动全屏,
        全屏=呈现.全屏,
        显示=呈现.显示,
        轨道=呈现.轨道,
    )


class 停靠意图:
    '停靠套件回调的名字保持英文，里面写的是这一会话的存储'

    def __init__(自身,会话标识:str,存储:右侧侧栏存储,打开标签:可调用,关闭标签:可调用|None,分栏:可调用|None):
        '记下这一会话'
        自身.会话标识=会话标识
        自身.存储=存储
        自身.打开标签=打开标签
        自身.关闭标签=关闭标签
        自身.分栏=分栏

    def focusTab(自身,标签标识:str):
        '聚焦这张签'
        自身.存储.聚焦标签(自身.会话标识,标签标识)

    def focusPane(自身,窗格标识:str):
        '聚焦这一格'
        自身.存储.聚焦窗格(自身.会话标识,窗格标识)

    def splitPane(自身,窗格标识:str):
        '分栏走控制器。没有就直接写存储'
        if 自身.分栏 is not None:
            自身.分栏(窗格标识)
            return
        自身.存储.分窗格(自身.会话标识,窗格标识)

    def addTab(自身,窗格标识:str):
        '新标签是向导，只看这一格'
        自身.打开标签(向导种类,{'paneId':窗格标识,'revealIfOpened':False})

    def closeTab(自身,标签标识:str):
        '关闭走控制器，好让资源先清理'
        if 自身.关闭标签 is not None:
            自身.关闭标签(标签标识)
            return
        自身.存储.关闭标签(自身.会话标识,标签标识)

    def duplicateTab(自身,标签标识:str):
        '复制这张签'
        自身.存储.复制标签(自身.会话标识,标签标识)

    def floatTab(自身,标签标识:str,矩形:dict|None=None):
        '浮出'
        自身.存储.浮出标签(自身.会话标识,标签标识,矩形)

    def unfloatPane(自身,窗格标识:str):
        '收回浮动窗'
        自身.存储.收回浮窗(自身.会话标识,窗格标识)

    def placeTab(自身,标签标识:str,到窗:str,下标:int):
        '放到条上的这个位置'
        自身.存储.安置标签(自身.会话标识,标签标识,到窗,下标)

    def dropTab(自身,标签标识:str,窗格标识:str,区:str):
        '投到这一格的这个区位'
        自身.存储.投放标签(自身.会话标识,标签标识,窗格标识,区)

    def moveFloat(自身,窗格标识:str,横:object,纵:object):
        '挪动浮动窗'
        自身.存储.移动浮动(自身.会话标识,窗格标识,横,纵)

    def resizeFloat(自身,窗格标识:str,矩形:dict):
        '缩放浮动窗'
        自身.存储.缩放浮动(自身.会话标识,窗格标识,矩形)

    def resizeSplit(自身,分割标识:str,尺寸表:list):
        '拖分割条'
        自身.存储.调整分割(自身.会话标识,分割标识,尺寸表)


class 侧栏面板(组件):
    '面板盒子和里面的停靠面。子组件只把坑摆进描述。'
    __样式表__=所有样式
    必需份额=('面板规格',)

    def __init__(自身,属性:dict):
        '只记份额'
        super().__init__(属性)

    def 规格(自身)->面板规格:
        '这一轮的面板输入'
        return 自身.属性['面板规格']

    def 计算铬材料(自身,规格:面板规格)->dict:
        '条尾两个按钮的份额'
        return {
            '会话标识':规格.会话标识,
            '全屏':规格.全屏,
            '存储':规格.存储,
            '切换全屏':规格.切换全屏,
            '快捷键':规格.快捷,
        }

    def 计算标签表(自身,快捷:tuple)->dict:
        '停靠套件的文案与键帽。分栏与关闭各有自己的快捷键标识'
        分栏键=None
        关闭键=None
        for 行 in 快捷:
            if type(行) is not dict or 'id' not in 行:
                continue
            if 行['id']=='pane.split':
                分栏键=行
            elif 行['id']=='page.close':
                关闭键=行
        return {
            'emptyPane':'空面板',
            'splitPane':'分栏',
            'splitPaneShortcut':None if 分栏键 is None else 分栏键['aria'],
            'splitPaneKeys':None if 分栏键 is None else 分栏键['keys'],
            'splitPaneDisabled':'已达两格上限',
            'splitPaneNarrow':'栏宽不足，拖宽侧边栏后再分栏',
            'closeTab':'关闭',
            'closeTabShortcut':None if 关闭键 is None else 关闭键['aria'],
            'closeTabKeys':None if 关闭键 is None else 关闭键['keys'],
            'addTab':'新标签页',
            'dockFloat':'收回到侧边栏',
            'closeFloat':'关闭',
            'dropZone':{'center':'移到这里','left':'左分栏','right':'右分栏',
                'top':'上分栏','bottom':'下分栏'},
        }

    def 计算材料(自身,规格:面板规格,表面:右栏表面)->dict:
        '停靠套件的份额'
        布局=表面.布局
        快捷=规格.快捷
        def 可加(窗格标识:str)->bool:
            '这一格还没有向导才能再加'
            地址=页面地址(向导种类)
            return 查找窗格内容标签(布局,窗格标识,地址,向导种类) is None

        def 渲正文(签:dict)->object|None:
            '正文坑。没有类型的签由标签槽自己写明还不能看'
            return 自身.取坑(自身.槽标识('正文',签))

        def 渲标题(签:dict)->object|None:
            '标题坑。没有类型就用打开时记下的字'
            return 自身.取坑(自身.槽标识('标题',签))

        def 渲菜单(签:dict,解散:可调用)->object|None:
            '菜单尾部的额外项'
            画槽=规格.渲染槽
            if not callable(画槽):
                return None
            return 画槽(席名右侧签菜单项,{'tab':签,'dismiss':解散})

        return {
            'state':布局,
            'canSplit':可分割(布局) and len(停靠窗格标识列表(布局))<2,
            'intents':停靠意图(
                规格.会话标识,规格.存储,规格.打开标签,
                规格.关闭标签,规格.分栏,
            ),
            'labels':自身.计算标签表(快捷),
            'renderTab':渲正文,
            'renderTabTitle':渲标题,
            'renderTabMenuItems':渲菜单,
            'chrome':None,#停靠套件的条尾控件要真节点，新版组件取不到子组件根
            'canAddTab':可加,
            'dropZones':'horizontal',
            'minPaneFraction':0.2,
            'hideSplitWhenBlocked':False,
            'onRoom':规格.报告房间,
        }

    def 槽标识(自身,席:str,签:dict)->str:
        '一张签在一类槽里的子组件标识'
        return 席+':'+str(签['id'])

    def 签材料(自身,规格:面板规格,签:dict)->dict:
        '一张签正文或标题的份额'
        return {
            '签':签,
            '席名':席名右侧签正文,
            '后备':None,
            '面板':规格,
            '标签域':规格.标签域,
        }

    def 子组件(自身)->tuple:
        '停靠面，以及每张签的正文与标题'
        规格=自身.规格()
        表面=规格.表面
        if 表面 is None:
            return ()
        声明=[('停靠',自身.停靠类(),自身.计算材料(规格,表面))]
        for 签号,签 in 表面.布局['tabs'].items():
            材料=自身.签材料(规格,签)
            声明.append((自身.槽标识('正文',签),标签槽,材料))
            标题材料=dict(材料)
            标题材料['席名']=席名右侧签标题
            标题材料['后备']=签.get('title')
            声明.append((自身.槽标识('标题',签),标签槽,标题材料))
        return tuple(声明)
    def 停靠类(自身)->type:
        '停靠面从套件取，避免本文件重复写一次递归布局'
        from ...ui_停靠套件 import 停靠面
        return 停靠面

    def 宽度样式(自身,规格:面板规格)->dict:
        '宽度随全屏与列宽变'
        if 规格.全屏:
            像素='100vw'
        elif 规格.宽度 is None:
            像素='100%'#列宽由帧的样式给出，面板铺满这一列
        elif type(规格.宽度) is str:
            像素=规格.宽度
        else:
            像素=str(规格.宽度)+'px'
        return {'width':像素,'--dsh-sidebar-width':像素}

    def 渲染(自身)->object:
        '面板盒：会话、呈现方式与展开位写在根上，里面只有停靠面的坑'
        规格=自身.规格()
        表面=规格.表面
        展开=False
        藏起=True
        if 表面 is not None:
            展开=表面.布局['expanded'] is True
            藏起=展开 is False and len(表面.布局['floats'] or ())==0
        属性={
            'class':'panel panelBody',
            'data-dsh-css':样式模块,
            'data-sidebar-right-session':str(规格.会话标识),
            'data-sidebar-right-panel':'fullscreen' if 规格.全屏 else 'push',
            'data-sidebar-right-open':展开,
            'aria-hidden':'true' if 藏起 else None,
        }
        return div(属性,自身.取坑('停靠'),自身.取坑('铬'),样式=自身.宽度样式(规格))