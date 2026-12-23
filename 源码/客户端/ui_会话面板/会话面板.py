'聊天视图侧栏里的会话面板：分区标题与体、停靠探针、覆盖关闭与拖排'
from __future__ import annotations
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from typing import TYPE_CHECKING as 仅类型检查
from pywebbridge.元素 import aside,div,h2,span,text
from ..ui_基础界面组件 import 组件
from ..ui_基础界面组件 import 合成观察
from ..ui_基础界面组件 import 模态层
from .元素标识 import 面板元素标识,开关元素标识
from .图标 import 图标拖柄
from .槽位 import 环境分区标识,槽名分区,槽名分区动作
from .可见性 import 呈现于
from .样式_会话面板 import 样式模块,所有样式
if 仅类型检查:
    from .分区 import 分区条目

__all__=['会话面板','会话面板规格','动效状态','样式模块','所有样式']

隐藏='hidden'#呈现为隐藏时的字，三个呈现值里只有它不画面板
减少动效条件='(prefers-reduced-motion: reduce)'#读者的系统级动效偏好

#组件订阅的事实名。发布方分别是会话面板状态、槽位登记表与分区顺序
会话面板变了='session-panel/changed'
槽位变了='slots/changed'
分区顺序变了='session-panel/order/changed'

探针计数=[0]


def 下一个探针键()->str:
    '每个面板一份探针标识，用来在同一页的探针表里区分多份面板'
    探针计数[0]=探针计数[0]+1
    return 'p'+str(探针计数[0])


@数据类(frozen=True)
class 动效状态:
    '面板的呈现与进出动效。退场期间留着上一次的呈现，动画结束才清'
    呈现:str
    够宽:bool
    阶段:object=None
    退场:object=None


@数据类(frozen=True)
class 落点:
    '拖排落点。落位只有 before 与 after'
    标识:str
    落位:str


@数据类(frozen=True)
class 会话面板份额:
    '''一轮面板从份额与钩子里读到的事实。
    分区列是已排好的分区条目；三个回调都可以缺席。
    '''
    会话标识:object
    呈现:str
    钉住:bool
    够宽:bool
    分区列:tuple
    关覆盖回调:object
    移动分区:object
    渲染槽:object


@数据类(frozen=True)
class 会话面板规格:
    '一轮渲染要读的全部事实。渲染呈现是退场期间仍然画出来的那个值'
    会话标识:object
    呈现:str
    渲染呈现:str
    分区列:tuple
    阶段:object
    钉住:bool
    关覆盖回调:object
    移动分区:object


def 读会话面板份额(属性:dict,探针键:str)->会话面板份额:
    '''外部份额只在这里读一次。
    必需 sessionId、状态与分区。
    状态 交出探针宽表与可见性；表里没有本探针按不够宽。
    关覆盖与移动分区直接调服务对象，renderSlot 缺席时对应动作不做事。
    '''
    if 'sessionId' not in 属性:
        raise ValueError('会话面板缺少 sessionId')
    会话标识=属性['sessionId']
    状态=属性['状态']
    够宽=状态.读探针宽().get(探针键) is True
    可见性=状态.读可见()
    钉住=可见性.get('pinned') is not False
    呈现=呈现于(够宽,可见性,会话标识)
    分区列=tuple(属性['分区'].读快照())
    关覆盖回调=状态.关覆盖
    移动分区=属性['分区'].移动
    渲染槽=None
    if 'renderSlot' in 属性:
        渲染槽=属性['renderSlot']
    return 会话面板份额(
        会话标识=会话标识,呈现=呈现,钉住=钉住,够宽=够宽,分区列=分区列,
        关覆盖回调=关覆盖回调,移动分区=移动分区,渲染槽=渲染槽)


def 推进动效(动效:动效状态,呈现:str,够宽:bool,减动:bool)->动效状态:
    '读者按开关显隐才播进出；够宽变化、换会话或减动立刻切'
    之前=动效.呈现
    if (之前==隐藏)==(呈现==隐藏):
        return 动效状态(
            呈现=呈现,够宽=够宽,阶段=动效.阶段,退场=动效.退场)
    if 动效.够宽!=够宽 or 减动 is True:
        return 动效状态(呈现=呈现,够宽=够宽)
    if 之前==隐藏:
        return 动效状态(呈现=呈现,够宽=够宽,阶段='enter')
    return 动效状态(呈现=呈现,够宽=够宽,阶段='exit',退场=之前)


def 可重排(分区列:tuple)->bool:
    '至少两块带拖柄的分区才可拖。带拖柄的是环境以外的分区'
    带柄=0
    for 分区 in 分区列:
        if 分区.标识!=环境分区标识:
            带柄=带柄+1
    return 带柄>=2


class 会话面板(组件):
    'conversation.chat.aside 条目：探针常在，面板按呈现画'
    __样式表__=所有样式
    需要页面能力=True
    必需份额=('状态','分区')
    __监听事件__=(会话面板变了,槽位变了,分区顺序变了)#可见性、分区名册与探针表任一变了就换自己

    def __init__(自身,属性:dict):
        '动效、拖排与合成守卫都从空开始'
        super().__init__(属性)
        if 'sessionId' not in 属性:
            raise ValueError('会话面板缺少 sessionId')
        自身.规格=None
        自身.动效=None
        自身.拖中=None
        自身.落点=None
        自身.合成=None
        自身.探针键=下一个探针键()
        自身.动作盒={}
        自身.体盒={}

    def 渲染(自身)->object:
        '探针常在；面板按渲染呈现画。整棵是外层不占布局的一层壳'
        规格=自身.对齐()
        探针属性={
            'class':'dockProbe',
            'data-dsh-css':样式模块,
            'data-session-panel-probe':'',
            'data-session-panel-reserve':'' if 规格.钉住 is True else None,
            'data-session-panel-moving':'' if 规格.阶段 != None else None,
        }
        子=[span(探针属性)]
        面板=自身.计算面板(规格)
        if 面板 != None:
            子.append(面板)
        return div({'style':'display:contents'},*子)

    def 对齐(自身)->会话面板规格:
        '份额、动效与槽位出口都在这里对齐一次'
        份额=读会话面板份额(自身.属性,自身.探针键)
        动效=自身.动效
        if 动效 == None:
            动效=动效状态(呈现=份额.呈现,够宽=份额.够宽)
        elif 动效.呈现!=份额.呈现 or 动效.够宽!=份额.够宽:
            减动=自身.属性['页面能力'].媒体查询命中(减少动效条件)
            动效=推进动效(动效,份额.呈现,份额.够宽,减动)
        自身.动效=动效
        渲染呈现=份额.呈现
        if 份额.呈现==隐藏 and 动效.退场 != None:
            渲染呈现=动效.退场
        自身.规格=会话面板规格(
            会话标识=份额.会话标识,呈现=份额.呈现,渲染呈现=渲染呈现,
            分区列=份额.分区列,阶段=动效.阶段,钉住=份额.钉住,
            关覆盖回调=份额.关覆盖回调,移动分区=份额.移动分区,
        )
        自身.取出口(份额)
        return 自身.规格

    def 取出口(自身,份额:会话面板份额):
        '每一分区的标题动作与体各取一次槽位出口。面板不画时不取'
        规格=自身.规格
        自身.动作盒={}
        自身.体盒={}
        if 规格.渲染呈现==隐藏:
            return None
        渲染=份额.渲染槽
        if 渲染 == None:
            return None
        属主={
            'presentation':规格.渲染呈现,
            'dismissOverlay':自身.关覆盖,
        }
        for 分区 in 份额.分区列:
            自身.动作盒[分区.标识]=渲染(
                槽名分区动作,{},{'entryKey':分区.标识})
            自身.体盒[分区.标识]=渲染(
                槽名分区,属主,{'only':分区.标识})
        return None

    def 计算面板(自身,规格:会话面板规格)->object|None:
        'aside 与各分区。隐藏时不画'
        if 规格.渲染呈现==隐藏:
            return None
        分区节点=[]
        for 分区 in 规格.分区列:
            分区节点.append(自身.计算分区(分区))
        面板属性={
            'id':面板元素标识(规格.会话标识),
            'class':'panel',
            'data-dsh-css':样式模块,
            'aria-label':'会话面板',
            'data-session-panel':规格.渲染呈现,
            '动画结束时':自身.动效完,
        }
        if 规格.阶段 != None:
            面板属性['data-session-panel-motion']=规格.阶段
        return aside(面板属性,*分区节点)

    def 计算分区(自身,分区:分区条目)->object:
        '一个分区：标题行与体。环境分区没有拖柄，也不能被拖动'
        规格=自身.规格
        #标题和槽位动作先放进标题行，可拖的分区再把拖柄接到同一行
        标题标识=面板元素标识(规格.会话标识)+'-'+str(分区.标识)
        头子=[h2({
            'id':标题标识,
            'class':'title',
            'data-dsh-css':样式模块,
        },text(分区.标题))]
        动作=[]
        if 分区.标识 in 自身.动作盒:
            盒=自身.动作盒[分区.标识]
            if 盒 != None:
                动作.append(盒)
        头子.append(div({'class':'actions','data-dsh-css':样式模块},*动作))
        可拖=分区.标识!=环境分区标识
        if 可拖 is True:
            头子.append(span({
                'class':'grip',
                'data-dsh-css':样式模块,
                'aria-hidden':'true',
                'data-session-panel-grip':'',
            },图标拖柄({})))
        头属性={'class':'head','data-dsh-css':样式模块}
        if 可拖 is True:
            头属性['draggable']='true'
            头属性['拖动开始时']=自身.计算开始拖回调(分区.标识)
            头属性['拖动结束时']=自身.计算结束拖回调()

        #分区体接在标题行后面，拖放落点写在分区根上
        体子=[]
        if 分区.标识 in 自身.体盒:
            盒=自身.体盒[分区.标识]
            if 盒 != None:
                体子.append(盒)
        体=div({'class':'body','data-dsh-css':样式模块},*体子)
        区属性={
            'class':'section',
            'data-dsh-css':样式模块,
            'aria-labelledby':标题标识,
            'data-session-panel-section':分区.标识,
            '拖过时':自身.计算经过回调(分区.标识),
            '拖离时':自身.计算拖离回调(分区.标识),
            '被放下时':自身.计算放下回调(分区.标识),
        }
        if 自身.拖中==分区.标识:
            区属性['data-dragging']=''
        if 自身.落点 != None and 自身.落点.标识==分区.标识:
            区属性['data-drop-target']=自身.落点.落位
        return div(区属性,div(头属性,*头子),体)

    def 计算开始拖回调(自身,标识:str)->可调用:
        '分区标题行的拖动开始'
        def 开始(事件:object|None=None):
            自身.开始拖动(标识,事件)
        return 开始

    def 计算结束拖回调(自身)->可调用:
        '分区标题行的拖动结束'
        def 结束(事件:object|None=None):
            自身.结束拖动(事件)
        return 结束

    def 计算经过回调(自身,标识:str)->可调用:
        '指针拖过一个分区'
        def 经过(事件:object|None=None):
            自身.拖过(标识,事件)
        return 经过

    def 计算拖离回调(自身,标识:str)->可调用:
        '指针离开一个分区'
        def 拖离(事件:object|None=None):
            自身.离开分区(标识,事件)
        return 拖离

    def 计算放下回调(自身,标识:str)->可调用:
        '指针在一个分区上放下'
        def 放下(事件:object|None=None):
            自身.落在分区(标识,事件)
        return 放下

    def 开始拖动(自身,标识:str,事件:object|None):
        '不够两块可动就取消这次拖动'
        if 事件 == None:
            return None
        规格=自身.规格
        if 规格 == None or 可重排(规格.分区列) is not True:
            事件.preventDefault()
            return None
        事件.dataTransfer.effectAllowed='move'
        事件.dataTransfer.setData(
            'application/x-dsh-session-panel-section',标识)
        自身.拖中=标识
        自身.落点=None
        自身.刷新()
        return None

    def 结束拖动(自身,事件:object|None=None):
        '清拖态'
        自身.拖中=None
        自身.落点=None
        自身.刷新()
        return None

    def 分区半边(自身,标识:str,事件:object)->str:
        '指针在分区上半是 before，否则 after；环境永远 after'
        if 标识==环境分区标识:
            return 'after'
        矩形=事件.currentTarget.getBoundingClientRect()
        if 事件.clientY<矩形.top+矩形.height/2:
            return 'before'
        return 'after'

    def 拖过(自身,标识:str,事件:object|None):
        '显示落点线。落点没变就不重画'
        if 事件 == None:
            return None
        if 自身.拖中 == None:
            return None
        事件.preventDefault()
        事件.dataTransfer.dropEffect='move'
        落位=自身.分区半边(标识,事件)
        if 自身.拖中==标识:
            下一=None
        else:
            下一=落点(标识=标识,落位=落位)
        if 自身.落点!=下一:
            自身.落点=下一
            自身.刷新()
        return None

    def 离开分区(自身,标识:str,事件:object|None):
        '指针真的离开分区才清落点。移到子节点也会报离开'
        if 事件 == None:
            return None
        矩形=事件.currentTarget.getBoundingClientRect()
        在横=事件.clientX>=矩形.left and 事件.clientX<矩形.right
        在纵=事件.clientY>=矩形.top and 事件.clientY<矩形.bottom
        if 在横 is True and 在纵 is True:
            return None
        if 自身.落点 == None or 自身.落点.标识!=标识:
            return None
        自身.落点=None
        自身.刷新()
        return None

    def 落在分区(自身,标识:str,事件:object|None):
        '拖着分区放到另一个分区上，交给 moveSection'
        if 事件 == None:
            return None
        if 自身.拖中 == None:
            return None
        事件.preventDefault()
        落位=自身.分区半边(标识,事件)
        规格=自身.规格
        if 规格 != None and 规格.移动分区 != None:
            规格.移动分区(自身.拖中,标识,落位)
        自身.拖中=None
        自身.落点=None
        自身.刷新()
        return None

    def 动效完(自身,事件:object|None=None):
        '只认面板自身的动画结束，行上的动画不算'
        if 事件 == None:
            return None
        if 事件.target != 事件.currentTarget:
            return None
        动效=自身.动效
        if 动效 == None:
            return None
        自身.动效=动效状态(呈现=动效.呈现,够宽=动效.够宽)
        自身.刷新()
        return None

    def 覆盖开着(自身)->bool:
        '覆盖层正在展示。退场期间不再响应点外与 Escape'
        if 自身.规格 == None:
            return False
        return 自身.规格.呈现=='overlay'

    def 取面板节点(自身)->object|None:
        '面板根。文档监听要看它在不在文档里'
        return 自身.属性['页面能力'].按ID查询元素(面板元素标识(自身.规格.会话标识))

    def 文档按下(自身,事件:object|None=None):
        '点外关掉覆盖。面板、页眉开关与打开着的菜单都算里面'
        if 事件 == None:
            return None
        if 自身.覆盖开着() is not True:
            return None
        面板=自身.取面板节点()
        if 面板 == None:
            return None
        if 自身.在内部(面板,事件.target) is True:
            return None
        关=自身.规格.关覆盖回调
        if 关 != None:
            关()
        return None

    def 在内部(自身,面板:object,目标:object|None)->bool:
        '面板、页眉开关与 role=menu 的浮层都算覆盖层里面'
        if 目标 == None:
            return False
        if 面板.contains(目标) is True:
            return True
        标识=开关元素标识(自身.规格.会话标识)
        开关=自身.属性['页面能力'].按ID查询元素(标识)
        if 开关 != None and 开关.contains(目标) is True:
            return True
        if 目标.closest != None:
            if 目标.closest('[role="menu"]') != None:
                return True
        return False

    def 文档按键(自身,事件:object|None=None):
        'Escape 关覆盖；焦点在面板里就把焦点还给页眉开关'
        if 事件 == None:
            return None
        if 自身.覆盖开着() is not True:
            return None
        if 事件.key!='Escape':
            return None
        面板=自身.取面板节点()
        if 面板 == None:
            return None
        合成=自身.确保合成(面板)
        if 合成['guards'](事件) is True:
            return None
        if 事件.defaultPrevented is True:
            return None
        if 模态层.是否在模态后(面板) is True:
            return None
        事件.preventDefault()
        能力=自身.属性['页面能力']
        焦在内=面板.contains(能力.页面焦点元素()) is True
        关=自身.规格.关覆盖回调
        if 关 != None:
            关()
        if 焦在内 is True:
            开关=能力.按ID查询元素(开关元素标识(自身.规格.会话标识))
            if 开关 != None:
                开关.focus()
        return None

    def 确保合成(自身,面板:object)->dict:
        '键盘合成守卫只在第一次用到时接上，生命周期内一直留着'
        if 自身.合成 != None:
            return 自身.合成
        自身.合成=合成观察.观察(面板.ownerDocument)
        return 自身.合成

    def 关覆盖(自身):
        '只关这一会话的覆盖层。份额没有回调时什么都不做'
        规格=自身.规格
        if 规格 == None:
            return None
        if 规格.关覆盖回调 != None:
            规格.关覆盖回调(规格.会话标识)
        return None

    def 拆除(自身):
        '卸合成，再走外壳'
        if 自身.合成 != None:
            自身.合成['dispose']()
            自身.合成=None
        super().拆除()
