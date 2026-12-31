'会话槽：页眉与滚动区里的活动视图'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,nav,span
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_渲染器 import 页面节点工具
lazy from ..约定.快照 import 会话阶段工具
lazy from .默认视图 import 视图快照读取工具
lazy from .视图选中项 import 默认视图标识,视图选中工具
lazy from .样式_会话根 import 样式模块,所有样式

__all__=[
    '会话页眉','会话','页眉规格','页眉规格工具','面包屑项','页签项',
    '会话规格','所有样式',
]

会话列表变了='session/list-changed'#会话列表适配层广播
会话视图变了='conversation/views-changed'#视图页签存储广播
会话存储变了='conversation/changed'#会话存储广播
会话变了='session/view-invalidated'#界面会话广播
对话变了='conversation/session-changed'#对话绑定广播
定义变了='conversation/definitions-changed'#会话定义注册表广播


@数据类(frozen=True)
class 面包屑项:
    '子智能体段走谱系槽，当前是链尾。'
    标识: object
    标题: str
    子智能体: bool
    当前: bool


@数据类(frozen=True)
class 页签项:
    '视图页签。标识是视图 id，标签是显示名，当前表示选中'
    标识: object
    标签: str
    当前: bool


@数据类(frozen=True)
class 页眉规格:
    '藏铬不画标题。无祖先时用会话标识补一段。多页签才画页签行。'
    藏铬: bool
    祖先: tuple
    页签: tuple
    显示页签: bool
    会话标识: object


@数据类(frozen=True)
class 会话规格:
    '空白或无视图标识时不画。检视与请求交给当前视图。'
    空白: bool
    视图标识: object
    检视: object
    请求: object


@数据类(frozen=True)
class 祖先摘要:
    '会话列表里一段祖先：标识、显示名与是否来自子智能体'
    标识:object
    显示名:str
    子智能体:bool


class 页眉规格工具:
    '祖先链、面包屑与页签的纯换算'

    @staticmethod
    def 计算祖先链(列表:object,会话标识:object)->list:
        '''从当前会话沿父级收成面包屑。
        环与断链都停；不是子智能体来源就停在当前这一段。'''
        链=[]
        见过=set()
        游标=会话标识
        while 游标 is not None:
            if 游标 in 见过:
                break
            见过.add(游标)
            if type(列表) is not dict:
                break
            行表=列表.get('byId')
            if type(行表) is not dict or 游标 not in 行表:
                break
            摘要=行表[游标]
            if type(摘要) is not dict:
                break
            #显示名先取 displayTitle，没有再用 title
            标题=''
            if 'displayTitle' in 摘要 and 摘要['displayTitle']:
                标题=摘要['displayTitle']
            elif 'title' in 摘要 and 摘要['title']:
                标题=摘要['title']
            来源=摘要.get('origin')
            链.insert(0,祖先摘要(标识=摘要['id'],显示名=标题,子智能体=来源=='subagent'))
            if 来源!='subagent':
                break
            游标=摘要.get('parentId')
        return 链

    @staticmethod
    def 读规格(属性:dict)->页眉规格:
        '''份额只在这里读一次。
        列表里断链时只保留已经收到的那几段；
        hideChrome 缺席时按不藏铬。'''
        会话标识=属性.get('sessionId')
        页签列=属性['视图存储'].读快照()
        选中标识=视图快照读取工具.读视图(属性['存储'].读快照())
        活动=视图选中工具.解析活动视图(页签列,选中标识)
        祖先=页眉规格工具.计算祖先链(属性['会话面'].list.取快照(),会话标识)
        藏铬=False
        if 'hideChrome' in 属性:
            藏铬=属性['hideChrome'] is True
        #按祖先顺序收成面包屑，最后一段是当前
        项列=[]
        序号=0
        for 摘要 in 祖先:
            最后=序号==len(祖先)-1
            项列.append(面包屑项(
                标识=摘要.标识,
                标题=摘要.显示名,
                子智能体=摘要.子智能体 is True,
                当前=最后,
            ))
            序号=序号+1
        #页签标签缺省就是视图 id
        页签=[]
        for 页 in 页签列:
            标识=页['id']
            标签=标识
            if 'label' in 页 and 页['label'] is not None:
                标签=页['label']
            页签.append(页签项(
                标识=标识,
                标签=标签,
                当前=活动 is not None and 活动['id']==标识,
            ))
        显示页签=藏铬 is not True and len(页签列)>1
        return 页眉规格(
            藏铬=藏铬,
            祖先=tuple(项列),
            页签=tuple(页签),
            显示页签=显示页签,
            会话标识=会话标识,
        )


class 会话页眉(组件):
    '''会话开始后画出标题、谱系、动作、工具、角标和视图页签。
    藏铬时不画标题集群，但角标仍在。'''
    __样式表__=所有样式
    必需份额=('视图存储','存储','会话面','renderSlot')
    __监听事件__=(会话列表变了,会话视图变了,会话存储变了)#会话列表或视图选择变了就换自己这一棵

    def 渲染(自身)->object:
        '面包屑、动作、工具与角标组成标题行，视图页签跟在其后'
        规格=页眉规格工具.读规格(自身.属性)
        谱系=自身.画谱系(规格)
        标题子=[]
        if 规格.藏铬 is not True:
            标题子.append(自身.计算标题集群(规格,谱系))
            标题子.append(div({
                'class':'headerUtilities',
                'data-dsh-css':样式模块,
            },*页面节点工具.收集节点(自身.属性['renderSlot'](
                'conversation.session.header.utilities',{}))))
        标题子.append(div({
            'class':'headerCorner',
            'data-dsh-css':样式模块,
            'data-conversation-header-corner':'',
        },*页面节点工具.收集节点(自身.属性['renderSlot'](
            'conversation.session.header.corner',{}))))
        子=[div({'class':'titleRow','data-dsh-css':样式模块},*标题子)]
        if 规格.显示页签 is True:
            子.append(自身.计算页签行(规格))
        return div({'style':'display:contents'},*子)

    def 画谱系(自身,规格:页眉规格)->tuple:
        '当前段与子智能体段把谱系槽接进面包屑，按祖先顺序一项一份'
        if 规格.藏铬 is True:
            return ()
        谱系=[]
        for 项 in 规格.祖先:
            if 项.当前 is not True and 项.子智能体 is not True:
                谱系.append(())
                continue
            属主={'lineageSessionId':项.标识,'displayTitle':项.标题}
            if 项.当前 is not True:
                属主['openTitle']=自身.计算打开回调(项.标识)
            谱系.append(tuple(页面节点工具.收集节点(自身.属性['renderSlot'](
                'conversation.session.header.lineage',属主))))
        return tuple(谱系)

    def 计算标题集群(自身,规格:页眉规格,谱系:tuple)->object:
        '面包屑与动作'
        段列=自身.计算段列(规格,谱系)
        if len(规格.祖先)==0:
            文='' if 规格.会话标识 is None else str(规格.会话标识)
            段列.append(span({
                'class':'crumbCurrent',
                'data-dsh-css':样式模块,
            },文))
        return div({
            'class':'titleCluster',
            'data-dsh-css':样式模块,
        },nav({
            'class':'crumbs',
            'data-dsh-css':样式模块,
            'aria-label':'会话层级',
        },*段列),div({
            'class':'headerActions',
            'data-dsh-css':样式模块,
        },*页面节点工具.收集节点(自身.属性['renderSlot'](
            'conversation.session.header.actions',{}))))

    def 计算段列(自身,规格:页眉规格,谱系:tuple)->list:
        '每一段祖先；子智能体段只有谱系槽认领时才替换标题'
        段列=[]
        序号=0
        for 项 in 规格.祖先:
            段子=[]
            if 序号>0:
                段子.append(span({
                    'class':'crumbSep',
                    'data-dsh-css':样式模块,
                },'/'))
            类名='crumb'
            if 项.子智能体 is True:
                类名=类名+' crumbSubagent'
            if 项.当前 is True:
                类名=类名+' crumbCurrent'
            认领=谱系[序号]
            标题=自身.计算标题(项,类名)
            if 项.子智能体 is True:
                if len(认领)>0:
                    段子.extend(认领)
                else:
                    段子.append(标题)
            #当前段在标题后接上谱系槽
            elif 项.当前 is True:
                段子.append(标题)
                段子.extend(认领)
            else:
                段子.append(标题)
            段列.append(span({
                'class':'crumbSeg',
                'data-dsh-css':样式模块,
            },*段子))
            序号=序号+1
        return 段列

    def 计算标题(自身,段条目:面包屑项,类名:str)->object:
        '当前段是 span，能点开的祖先段是 button'
        if 段条目.当前 is True:
            return span({'class':类名,'data-dsh-css':样式模块},段条目.标题)
        return button({
            'class':类名,
            'data-dsh-css':样式模块,
            'type':'button',
            '被点击时':自身.计算打开回调(段条目.标识),
        },段条目.标题)

    def 计算页签行(自身,规格:页眉规格)->object:
        '视图页签；当前页标 active 与 aria-selected'
        钮列=[]
        for 页 in 规格.页签:
            类='tab tabActive' if 页.当前 is True else 'tab'
            钮列.append(button({
                'class':类,
                'data-dsh-css':样式模块,
                'type':'button',
                'role':'tab',
                'aria-selected':'true' if 页.当前 is True else 'false',
                '被点击时':自身.计算选页回调(页.标识),
            },页.标签))
        return div({
            'class':'tabs',
            'data-dsh-css':样式模块,
            'role':'tablist',
            'data-conversation-tabs':'',
        },*钮列)

    def 计算打开回调(自身,标识:object)->可调用:
        '打开这条祖先会话'
        def 打开(事件:object=None):
            '谱系段被点开'
            自身.属性['open'](标识)
        return 打开

    def 计算选页回调(自身,标识:object)->可调用:
        '切到这个已登记视图'
        def 选页(事件:object=None):
            '页签被点开'
            自身.属性['selectView'](标识)
        return 选页


class 会话(组件):
    '''滚动区里的活动视图。
    空白英雄阶段清空视图，同时把草稿交给持久化；
    配置没变就不搬客户端的输入框。'''
    __样式表__=所有样式
    必需份额=('视图存储','视图定义','会话','对话绑定','存储',
        'renderSlot','bindDraftPersistence','openView')
    __监听事件__=(会话视图变了,定义变了,会话存储变了,会话变了,对话变了)#视图或会话变了就换自己这一棵

    def __init__(自身,属性:dict):
        '草稿持久化的拆除器只留一份'
        super().__init__(属性)
        自身.已挂草稿=False
        自身.拆草稿=None

    def 渲染(自身)->object:
        '视图区类名与当前视图标识写在根上，根里只有当前视图'
        规格=自身.读规格()
        自身.绑草稿()
        属性={'class':'viewArea','data-dsh-css':样式模块}
        if 规格.视图标识 is not None:
            属性['data-conversation-view']=规格.视图标识
        return div(属性,*自身.画视图(规格))

    def 读规格(自身)->会话规格:
        '''份额只在这里读一次。
        空白会话不留视图；
        没有选中视图时先退回默认视图，会话本身空白时才真的没有。'''
        属性=自身.属性
        页签列=属性['视图存储'].读快照()
        检视=自身.算检视(页签列)
        选中标识=视图快照读取工具.读视图(属性['存储'].读快照())
        活动=视图选中工具.解析活动视图(页签列,选中标识)
        会话=属性['会话'].读快照()
        对话=属性['对话绑定'].读快照()
        空白=False
        if 会话 is not None and 会话.还是空白:
            if 对话 is not None and 会话阶段工具.会话阶段(会话,对话)=='blank':
                空白=True
        视图标识=None
        if 空白 is not True:
            视图标识=属性.get('view')
            if 视图标识 is None and 活动 is not None:
                视图标识=活动['id']
            if 视图标识 is None:
                会话空白=False if 会话 is None else 会话.还是空白
                if 会话空白 is not True:
                    视图标识=默认视图标识
        请求=视图快照读取工具.读视图请求(属性['存储'].读快照())
        return 会话规格(
            空白=空白,
            视图标识=视图标识,
            检视=检视,
            请求=请求,
        )

    def 算检视(自身,页签列:list)->可调用|None:
        '第一个带工具焦点、且页签里有的视图定义'
        目标=None
        for 定义 in 自身.属性['视图定义'].entries():
            if 定义.get('toolCallFocus') is None:
                continue
            for 页 in 页签列:
                if 页['id']==定义['target']:
                    目标=定义
                    break
            if 目标 is not None:
                break
        if 目标 is None:
            return None

        def 检视调用(调用标识:object):
            '打开那个视图并聚焦这次调用'
            自身.属性['openView'](目标['target'],目标['toolCallFocus'](调用标识))
        return 检视调用

    def 画视图(自身,规格:会话规格)->tuple:
        '空白没有视图；否则只挂当前这一个视图'
        if 规格.空白 is True or 规格.视图标识 is None:
            return ()
        属性=自身.属性
        子=属性['renderSlot']('conversation.view',{
            'inspectCall':规格.检视,
            'viewRequest':规格.请求,
            'openView':属性['openView'],
            'completeViewRequest':属性['存储'].完成视图请求,
        },{'only':规格.视图标识})
        return tuple(页面节点工具.收集节点(子))

    def 绑草稿(自身):
        '草稿持久化在一次挂载里只接一次。首次同步由输入壳的变化镜像负责，渲染里不写存储'
        if 自身.已挂草稿 is True:
            return
        属性=自身.属性
        自身.拆草稿=属性['bindDraftPersistence'](属性['存储'].设草稿)
        自身.已挂草稿=True

    def 拆除(自身):
        '先退草稿持久化，再让外壳退订'
        if callable(自身.拆草稿):
            自身.拆草稿()
            自身.拆草稿=None
        super().拆除()
