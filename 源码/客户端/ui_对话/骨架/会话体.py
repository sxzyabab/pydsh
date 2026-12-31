'共享会话体：视图、撰写器竖栈与宽度手柄'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_渲染器 import 页面节点工具
lazy from ...ui_会话 import 状态变了
lazy from .宽度控件 import 会话宽度控件
lazy from .空主视觉 import 英雄壳,英雄鱼,工作区选择按钮,工作区工具
lazy from .样式_会话根 import 样式模块,所有样式

__all__=[
    '会话体','撰写器栈','栏规格','栈规格','所有样式',
]

英雄占位='描述你想要构建的内容, / 调用指令, @ 文件或对话'
选择占位='选择一个工作区开始'

#状态变了 来自 ui_会话 的装配模块
会话变了='session/view-invalidated'#界面会话广播
会话列表变了='session/list-changed'#会话列表适配层广播
工作区列表变了='workspaces/changed'#工作区注册表广播
输入变了='conversation/input-changed'#输入壳广播
撰写阻断变了='conversation/composer-block-changed'#撰写器阻断表广播


class 会话体份额工具:
    '会话体份额里的两份现读值'

    @staticmethod
    def 读待定交互(uiSession:object,会话标识:object)->object|None:
        '当前会话的待定交互。没有会话、没有这一行或行里没有时都是 None'
        if 会话标识 is None:
            return None
        状态=uiSession.读状态(会话标识)
        if type(状态) is not dict:
            return None
        return 状态.get('pendingInteraction')

    @staticmethod
    def 读阻断(属性:dict)->object|None:
        '这一会话的撰写器阻断。根上没有阻断源时没有阻断'
        源=属性.get('阻断源')
        if 源 is None:
            return None
        return 源.读()


@数据类(frozen=True)
class 栏规格:
    '禁用时占位改选工作区，并带上选择器开合。有阻断则占位写原因。'
    变体: str
    禁用: bool
    占位: object
    阻断: object
    选择器开: bool


@数据类(frozen=True)
class 栈规格:
    '无会话仍把撰写器留在回退栈。惰性禁用，被挡时带上阻断。'
    会话标识: object
    英雄: bool
    惰性: bool
    阻断: object
    选中标识: object
    撰写器栏: 栏规格


class 撰写器栈(组件):
    '''撰写器竖栈：英雄壳、工作区行、停靠与栏。
    英雄行里的工作区选择按钮由渲染器按 子组件 安放，菜单的锚就是它的坑；
    它作为撰写链的回退常驻，被接管时链把它藏起但不拆。'''
    __样式表__=所有样式
    必需份额=('英雄','renderSlot','selectWorkspace','会话面','工作区','uiSession')
    __监听事件__=(会话变了,会话列表变了,工作区列表变了,输入变了,状态变了,撰写阻断变了)#份额里的服务对象每次现读，事件到了本件自己重算

    def __init__(自身,属性:dict):
        '工作区菜单的展开态留在实例上'
        super().__init__(属性)
        自身.选择器开=False

    def 子组件(自身)->tuple:
        '英雄行里的工作区选择按钮。选择钮自己算标题，这里只给数据源与开合'
        if 自身.属性.get('英雄') is not True:
            return ()
        属性=自身.属性
        return (('选择钮',工作区选择按钮,{
            'sessionId':属性.get('sessionId'),
            '工作区':属性['工作区'],
            '会话面':属性['会话面'],
            'menuOpen':自身.选择器开,
            'onClick':自身.切换选择器,
        }),)

    def 渲染(自身)->object:
        '英雄壳与工作区行只在该阶段出现，停靠与栏常在'
        规格=自身.读规格()
        类名='composerStack'
        if 规格.英雄 is True:
            类名=类名+' composerHero'
        子=[]
        if 规格.英雄 is True:
            子.append(英雄壳(自身.画品牌()))
            子.append(自身.画英雄行(规格))
        子.extend(自身.画停靠())
        子.extend(页面节点工具.收集节点(自身.属性['renderSlot'](
            'conversation.composer.bar',自身.栏份额(规格.撰写器栏))))
        return div({'class':类名,'data-dsh-css':样式模块},*子)

    def 画品牌(自身)->list:
        '品牌标槽；没人认领时画静止的英雄鱼'
        品牌=页面节点工具.收集节点(自身.属性['renderSlot']('conversation.hero.brand.mark',{}))
        if len(品牌)==0:
            return [英雄鱼()]
        return 品牌

    def 画英雄行(自身,规格:栈规格)->object:
        '工作区选择按钮、工作区槽、预设与选项排成一行'
        行子=list(页面节点工具.收集节点(自身.取坑('选择钮')))
        行子.extend(页面节点工具.收集节点(自身.属性['renderSlot'](
            'conversation.hero.workspace',{
                'open':自身.选择器开,
                'anchorRef':{'current':自身.取坑('选择钮')},
                'selectedId':规格.选中标识,
                'onPick':自身.挑选,
                'onClose':自身.关闭选择器,
            })))
        行子.extend(页面节点工具.收集节点(自身.属性['renderSlot'](
            'conversation.hero.agentPreset',{})))
        if 规格.会话标识 is not None:
            行子.append(div({
                'class':'heroOptions',
                'data-dsh-css':样式模块,
            },*页面节点工具.收集节点(自身.属性['renderSlot']('conversation.hero.options',{}))))
        return div({
            'class':'heroWorkspaceRow',
            'data-dsh-css':样式模块,
        },*行子)

    def 画停靠(自身)->tuple:
        '有会话也有输入态才画停靠'
        属性=自身.属性
        会话源=属性.get('会话')
        输入壳=属性.get('输入壳')
        if 会话源 is None or 输入壳 is None:
            return ()
        return tuple(页面节点工具.收集节点(属性['renderSlot'](
            'conversation.input.dock',{
                'session':会话源.读快照(),
                'input':输入壳.读输入(),
            })))

    def 栏份额(自身,栏:栏规格)->dict:
        '撰写器栏的份额由规格算好'
        主={
            'variant':栏.变体,
            'disabled':栏.禁用,
        }
        if 栏.占位 is not None:
            主['placeholder']=栏.占位
        if 栏.禁用 is True:
            主['workspacePickerOpen']=栏.选择器开
            主['onRequestWorkspace']=自身.打开选择器
        if 栏.阻断 is not None:
            主['blocked']=栏.阻断
        return 主

    def 读规格(自身)->栈规格:
        '会话标识、英雄态、阻断与栏的份额都按这一轮的份额算'
        属性=自身.属性
        会话标识=属性.get('sessionId')
        英雄=属性.get('英雄') is True
        阻断=会话体份额工具.读阻断(属性)
        挡原因=None
        if 阻断 is not None:
            挡原因=''
            if type(阻断) is dict:
                挡原因=阻断.get('reason','')
        会话工作区=None
        工作区=工作区工具.读工作区(属性['工作区'])
        if 工作区 is not None:
            会话工作区=工作区.找工作区(会话标识)
        选中=None
        if 会话工作区 is not None:
            选中=会话工作区.标识
        return 栈规格(
            会话标识=会话标识,
            英雄=英雄,
            惰性=会话标识 is None,
            阻断=阻断,
            选中标识=选中,
            撰写器栏=自身.算栏(英雄,会话标识 is None,挡原因,阻断),
        )

    def 算栏(自身,英雄:bool,惰性:bool,挡原因:str|None,阻断:object|None)->栏规格:
        '撰写器栏的份额'
        变体='hero' if 英雄 is True else 'composer'
        占位=None
        if 惰性 is True:
            占位=选择占位
        elif 阻断 is not None:
            占位=挡原因
        elif 英雄 is True:
            占位=英雄占位
        return 栏规格(
            变体=变体,
            禁用=惰性,
            占位=占位,
            阻断=阻断,
            选择器开=自身.选择器开 if 惰性 is True else False,
        )

    def 切换选择器(自身):
        '打开或关上工作区菜单'
        自身.选择器开=not 自身.选择器开
        自身.刷新()

    def 打开选择器(自身):
        '无工作区时从撰写器请求打开菜单'
        自身.选择器开=True
        自身.刷新()

    def 关闭选择器(自身):
        '菜单自己关上'
        自身.选择器开=False
        自身.刷新()

    def 挑选(自身,工作区标识:object):
        '关掉菜单再交给 selectWorkspace。迁移失败继续抛出，让调用方看见'
        自身.选择器开=False
        自身.刷新()
        自身.属性['selectWorkspace'](工作区标识)


class 会话体(组件):
    '''共享会话体的骨架：滚动体里的视图、撰写器座位与宽度手柄。
    撰写器竖栈是撰写链的回退，被接管时链把它藏起但不拆。'''
    __样式表__=所有样式
    必需份额=('工作区','uiSession','renderSlot','renderSlotChain',
        'selectWorkspace','会话面')
    __监听事件__=(会话变了,会话列表变了,输入变了,状态变了,撰写阻断变了)#根上的阶段与视图都跟着会话变

    def 子组件(自身)->tuple:
        '撰写器竖栈与宽度手柄。栈的份额里给服务对象，它自己现读'
        属性=自身.属性
        return (
            ('栈',撰写器栈,{
                '英雄':属性.get('hero') is True,
                'sessionId':属性.get('sessionId'),
                '会话':属性.get('会话'),
                '输入壳':属性.get('输入壳'),
                '阻断源':属性.get('阻断源'),
                '工作区':属性['工作区'],
                'uiSession':属性['uiSession'],
                '会话面':属性['会话面'],
                'selectWorkspace':属性['selectWorkspace'],
                'renderSlot':属性['renderSlot'],
            }),
            ('宽度',会话宽度控件,{'phase':属性.get('phase')}),
        )

    def 渲染(自身)->object:
        '滚动体里是视图与撰写器座位，宽度手柄接在内容区末尾'
        属性=自身.属性
        会话标识=属性.get('sessionId')
        阶段=属性.get('phase')
        类名='body'
        if 属性.get('variant')=='embedded':
            类名=类名+' embeddedBody'
        根={'class':类名,
            'data-dsh-css':样式模块,
            'data-conversation-content':'',
            'data-conversation-region':'chat',
            'data-content-phase':'' if 阶段 is None else str(阶段),
        }
        if 会话标识 is not None:
            根['data-conversation-session']=str(会话标识)
        #无会话时链只留回退栈，有会话则把待定交互送进撰写器锚
        会话源=属性.get('会话')
        锚=属性['renderSlotChain']('conversation.composer',{
            'sessionId':会话标识,
            'session':None if 会话源 is None else 会话源.读快照(),
            'pendingInteraction':会话体份额工具.读待定交互(属性['uiSession'],会话标识),
        },{
            'fallback':自身.取坑('栈'),
            'fallbackOnly':会话标识 is None,
            'overlay':True,
        })
        子=[div({
            'class':'scrollBody',
            'data-dsh-css':样式模块,
            'data-conversation-scroll':'',
        },
            div({'style':'display:contents'},*自身.画视图(会话标识)),
            div({
                'class':'composerSeat',
                'data-dsh-css':样式模块,
                'data-composer-seat':'',
                'data-conversation-region':'composer',
            },*页面节点工具.收集节点(锚)),
        )]
        子.extend(页面节点工具.收集节点(自身.取坑('宽度')))
        return div(根,*子)

    def 画视图(自身,会话标识:object)->tuple:
        '空会话不画视图；有会话就画当前视图'
        if 会话标识 is None:
            return ()
        return tuple(页面节点工具.收集节点(自身.属性['renderSlot']('conversation.session',{})))
