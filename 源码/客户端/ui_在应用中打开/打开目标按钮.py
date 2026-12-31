'文件和目录共用的分体按钮：默认动作与应用菜单。菜单贴着按钮，由 CSS 锚点定位。'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,img,span,text
lazy from ..ui_基础界面组件 import 摆位规格,锚名工具
lazy from ..ui_基础界面组件 import 具名图标
lazy from ..ui_基础界面组件 import 组件
lazy from .样式_打开目标按钮 import 样式模块,所有样式

__all__=[
    '打开目标控件','打开应用','快捷键提示','打开操作',
    '打开目标规格','读打开目标规格',
    '样式模块','所有样式',
]


################################ 份额 ################################

@数据类(frozen=True)
class 打开应用:
    '''一只可选应用。
    图标为 None 时按钮画右上箭头；默认只有宿主明确标 true 才为真。'''
    标识:str
    名称:str
    图标:str|None=None
    默认:bool=False


@数据类(frozen=True)
class 快捷键提示:
    '按钮要显示的一段快捷键。无障碍名缺席时为 None'
    键列:tuple=()
    无障碍:str|None=None


@数据类(frozen=True)
class 打开操作:
    '''一次打开意图。种类是 default、application 或 reveal。
    application 时标识是被点名的应用。'''
    种类:str
    标识:str|None=None


@数据类(frozen=True)
class 打开目标规格:
    '一轮分体按钮的只读形状。渲染只读这里'
    种类:str='directory'
    应用列:tuple=()
    默认标识:str|None=None
    加载中:bool=False
    失败:bool=False
    是否忙碌:bool=False
    显眼:bool=False
    路径:str|None=None
    快捷键:快捷键提示|None=None
    执行:可调用|None=None
    刷新关联:可调用|None=None


def 读打开目标规格(属性:object)->打开目标规格:
    '''外部份额只在这里读一次。
    属性不是 dict 时抛 TypeError。
    kind 只有 file 才算文件，其余按目录。
    applications 缺席或为 None 时是空元组，否则必须是 list 或 tuple，
    且每一项必须是 打开应用，否则抛 TypeError。
    defaultId 缺席或为 None 时没有默认，否则转成字符串。
    failed、loading、busy、prominent 只有 True 才算。
    absolutePath 缺席或为 None 时没有路径，否则转成字符串。
    shortcut 缺席或为 None 时没有快捷键，否则必须是 快捷键提示。
    execute 必需且必须可调用，否则抛 ValueError。
    refresh 缺席或为 None 时没有刷新回调，否则必须可调用。
    '''
    if type(属性) is not dict:
        raise TypeError('打开目标按钮的份额必须是 dict')
    种类='file' if 属性.get('kind')=='file' else 'directory'
    应用列=[]
    原始=属性.get('applications')
    if 原始 is not None:
        if type(原始) not in (list,tuple):
            raise TypeError('打开目标按钮的 applications 必须是 list 或 tuple')
        for 项 in 原始:
            if type(项) is not 打开应用:
                raise TypeError('打开目标按钮的每个应用必须是 打开应用')
            应用列.append(项)
    默认标识=属性.get('defaultId')
    if 默认标识 is not None:
        默认标识=str(默认标识)
    路径=属性.get('absolutePath')
    if 路径 is not None:
        路径=str(路径)
    快捷键=属性.get('shortcut')
    if 快捷键 is not None and type(快捷键) is not 快捷键提示:
        raise TypeError('打开目标按钮的 shortcut 必须是 快捷键提示')
    执行=属性.get('execute')
    if callable(执行) is not True:
        raise ValueError('打开目标按钮缺少可调用的 execute')
    刷新=属性.get('refresh')
    if 刷新 is not None and callable(刷新) is not True:
        raise ValueError('打开目标按钮的 refresh 必须可调用')
    return 打开目标规格(
        种类=种类,
        应用列=tuple(应用列),
        默认标识=默认标识,
        加载中=属性.get('loading') is True,
        失败=属性.get('failed') is True,
        是否忙碌=属性.get('busy') is True,
        显眼=属性.get('prominent') is True,
        路径=路径,
        快捷键=快捷键,
        执行=执行,
        刷新关联=刷新,
    )


################################ 应用图标 ################################

class 应用名工具:
    '把按钮文字里的应用名模板换成具体名字'

    @staticmethod
    def 套应用(模板:str,应用名:str)->str:
        '把文字里的 {app} 换成应用名'
        return 模板.replace('{app}',应用名)


################################ 分体按钮 ################################

class 打开目标控件(组件):
    '''文件和目录共用一套分体按钮。

    子类只交 读规格：一条 打开目标规格 与自己的 必需份额、__监听事件__。
    菜单开着时按钮照画，菜单列按按钮上的锚名定位，留在同一棵描述里。
    文件的显示位置永远排在菜单最后，只有没有应用时才当成默认。'''
    __样式表__=所有样式

    def __init__(自身,属性:dict):
        '记下这一轮份额，以及菜单、本次操作与失败图标的状态'
        super().__init__(属性)
        自身.规格=None
        自身.菜单开=False
        自身.在飞=False
        自身.代次=0
        自身.上次路径=None
        自身.横幅=None
        自身.失败源=set()
        自身.菜单锚名=锚名工具.新锚名('打开目标')#锚名一次算定，按钮与菜单写同一个字符串

    def 读规格(自身)->打开目标规格:
        '这一轮的分体按钮规格。子类按自己的来源读'
        raise NotImplementedError(type(自身).__name__+' 没有实现 读规格')

    def 要画(自身,规格:打开目标规格)->bool:
        '这一轮画不画。没有可点名应用时目录按钮不出现'
        return True

    def 渲染(自身)->object:
        '分体按钮，菜单开着时把它接在后面'
        规格=自身.读规格()
        if 规格.路径!=自身.上次路径:
            自身.代次=自身.代次+1
            自身.菜单开=False
            自身.在飞=False
            自身.失败源=set()
            自身.横幅=None
            自身.上次路径=规格.路径
        自身.规格=规格
        if 自身.要画(规格) is not True:
            return span({'style':'display:contents'})
        子=[自身.计算分体(规格)]
        横幅=自身.横幅
        if 横幅 is not None:
            子.append(span({
                'class':'failed',
                'data-dsh-css':样式模块,
                'role':'alert',
            },横幅))
        菜单=自身.计算菜单(规格)
        if 菜单 is not None:
            子.append(菜单)
        return div({'class':'menuAnchor','data-dsh-css':样式模块},*子)

    def 偏好应用(自身)->打开应用|None:
        '''这一轮主钮点名的应用。
        文件优先宿主标的默认，其次列表第一项；目录只认默认标识。'''
        规格=自身.规格
        首选=None
        for 应用 in 规格.应用列:
            if 应用.标识==规格.默认标识:
                首选=应用
                break
        if 首选 is None and 规格.种类=='file':
            if len(规格.应用列)>0:
                首选=规格.应用列[0]
        return 首选

    def 揭示默认(自身)->bool:
        '文件没有可点名应用时，主钮改成显示文件位置'
        规格=自身.规格
        if 规格.种类!='file':
            return False
        if 规格.加载中 is True:
            return False
        return 自身.偏好应用() is None

    def 禁用(自身)->bool:
        '进行中、宿主忙或关联还在查时都不响应'
        规格=自身.规格
        return 自身.在飞 or 规格.是否忙碌 or 规格.加载中

    def 有菜单(自身)->bool:
        '关联还在查、失败，或除默认动作外还有别的选择'
        额外=1 if 自身.规格.种类=='file' else 0
        if 自身.规格.加载中 or 自身.规格.失败:
            return True
        return len(自身.规格.应用列)+额外>1

    def 记下失败(自身,来源:object):
        '这张图失败过。同地址以后直接画箭头'
        if 来源 is None or 来源 in 自身.失败源:
            return
        自身.失败源.add(来源)
        自身.刷新()

    def 计算应用图(自身,来源:object,边:int)->object:
        '一张应用图。失败过的地址直接画右上箭头'
        已失败=来源 is not None and 来源 in 自身.失败源
        if 来源 is None or 已失败:
            return 具名图标.右上16({'size':边})

        def 出错(事件:object=None):
            '这张图加载失败：交给业主记住地址'
            自身.记下失败(来源)

        return img({
            '出错时':出错,
            'class':'appIcon',
            'data-dsh-css':样式模块,
            'src':来源,
            'alt':'',
            'width':str(边),
            'height':str(边),
            'draggable':'false',
        })

    def 计算主图(自身,边:int)->object:
        '查询中画占位，揭示默认画文件夹，其余画应用图'
        if 自身.规格.加载中 and 自身.偏好应用() is None:
            return 主图占位(边)
        if 自身.揭示默认():
            return 具名图标.开文件夹线16({'size':边})
        偏好=自身.偏好应用()
        源=None if 偏好 is None else 偏好.图标
        return 自身.计算应用图(源,边)

    def 计算分体(自身,规格:打开目标规格)->object:
        '分体按钮的两半。属性由这一轮的规格算，不读节点'
        显眼=规格.显眼
        边=18 if 显眼 else 13
        禁用=自身.禁用()
        偏好=自身.偏好应用()
        主标签='显示文件位置'
        if 偏好 is not None:
            主标签=应用名工具.套应用('用 {app} 打开',偏好.名称)
        提示=主标签
        if 规格.快捷键 is not None:
            for 键 in 规格.快捷键.键列:
                提示=提示+' '+str(键)
        文件紧凑=规格.种类=='file' and not 显眼
        主属性={
            'type':'button',
            'class':'main',
            'data-dsh-css':样式模块,
            'title':提示,
            '被点击时':自身.按主钮,
        }
        if 禁用:
            主属性['disabled']=True
        if not 显眼:
            主属性['aria-label']=主标签
        if 规格.快捷键 is not None:
            if 规格.快捷键.无障碍:
                主属性['aria-keyshortcuts']=规格.快捷键.无障碍
        if 文件紧凑:
            主属性['data-open-path-open']=''
        if 显眼:
            主属性['data-open-path-unpreviewable']=''
        主钮子=[自身.计算主图(边)]
        if 显眼:
            主钮子.append(text('显示文件位置' if 自身.揭示默认() else '打开'))
        分属性={
            'class':'split',
            'data-dsh-css':样式模块,
            'data-open-target':规格.种类,
            'data-size':'large' if 显眼 else 'compact',
            'data-state':'busy' if 禁用 else 'idle',
        }
        分钮子=[button(主属性,*主钮子)]
        if 自身.有菜单():
            分钮子.append(菜单箭头(显眼,禁用,文件紧凑,自身.菜单开,自身.按箭头))
        return div(分属性,*分钮子,样式={'anchor-name':自身.菜单锚名})

    def 计算菜单(自身,规格:打开目标规格)->object|None:
        '菜单列。查询中先给一句话，失败给一句，正常是应用与显示位置'
        if 自身.菜单开 is not True or 自身.禁用() or not 自身.有菜单():
            return None
        行=[]
        if 规格.加载中:
            行.append(div({
                'class':'菜单标',
                'data-dsh-css':样式模块,
            },'正在查询可用的应用…'))
        elif 规格.失败:
            行.append(div({
                'class':'菜单标',
                'data-dsh-css':样式模块,
            },'无法获取应用列表'))
        else:
            偏好=自身.偏好应用()
            for 应用 in 规格.应用列:
                if 偏好 is not None and 应用.标识==偏好.标识:
                    标签=应用名工具.套应用('{app}（默认）',应用.名称)
                else:
                    标签=应用.名称
                行.append(button({
                    'type':'button',
                    'class':'菜单项',
                    'data-dsh-css':样式模块,
                    '被点击时':自身.点菜单项(应用.标识),
                },自身.计算应用图(应用.图标,14),span({},标签)))
        if 规格.种类=='file':
            脚标签='显示文件位置'
            if 自身.揭示默认():
                脚标签=应用名工具.套应用('{app}（默认）','显示文件位置')
            行.append(button({
                'type':'button',
                'class':'菜单项',
                'data-dsh-css':样式模块,
                '被点击时':自身.点菜单项('reveal'),
            },具名图标.开文件夹线16({'size':14}),span({},脚标签)))
        return div({
            'class':'菜单列',
            'data-dsh-css':样式模块,
            'role':'menu',
        },*行,样式=摆位规格(
            锚点侧='bottom',对齐='end',间隙=4,边距=12).定位样式(自身.菜单锚名))

    def 跑(自身,操作:打开操作):
        '先关上菜单，再执行这一次打开。同时只跑一次'
        自身.菜单开=False
        if 自身.在飞:
            return
        自身.在飞=True
        本轮代次=自身.代次
        自身.刷新()
        try:
            失败=自身.规格.执行(操作)
        except Exception:
            if 自身.代次==本轮代次:
                自身.在飞=False
                自身.刷新()
            raise
        if 自身.代次!=本轮代次:
            return
        自身.在飞=False
        if 失败=='revealError':
            自身.横幅='无法显示文件位置，请重试'
        elif 失败 is not None:
            自身.横幅='打开失败，请重试'
        自身.刷新()

    def 按主钮(自身,事件:object=None):
        '没有应用就显示位置，否则打开默认或当前点名的应用'
        if 自身.揭示默认():
            自身.跑(打开操作(种类='reveal'))
            return
        偏好=自身.偏好应用()
        if 偏好 is not None and 偏好.标识!=自身.规格.默认标识:
            自身.跑(打开操作(种类='application',标识=偏好.标识))
            return
        自身.跑(打开操作(种类='default'))

    def 按箭头(自身,事件:object=None):
        '打开菜单前刷新关联。再点一次关上'
        if 自身.菜单开 is not True:
            刷新=自身.规格.刷新关联
            if 刷新 is not None:
                刷新()
        自身.菜单开=not 自身.菜单开
        自身.刷新()

    def 点菜单项(自身,标识:str)->可调用:
        '菜单项变成显示位置，或打开点名的应用'
        def 点击_菜单项(事件:object=None):
            '一项一次'
            if 标识=='reveal':
                自身.跑(打开操作(种类='reveal'))
                return
            自身.跑(打开操作(种类='application',标识=标识))
        return 点击_菜单项


class 主图占位(span):
    '查询中还没拿到偏好应用时的占位'

    def __init__(自身,边:int):
        super().__init__({
            'class':'skeleton',
            'data-dsh-css':样式模块,
            'aria-hidden':'true',
            'data-open-target-skeleton':'',
        },样式={
            'width':str(边)+'px',
            'height':str(边)+'px',
        })


class 菜单箭头(button):
    '菜单开关的一半。展开状态写进属性'

    def __init__(自身,显眼:bool,禁用:bool,文件紧凑:bool,菜单开:bool,点击:可调用):
        箭头尺寸=14 if 显眼 else 10
        属性={
            'type':'button',
            'class':'chevron',
            'data-dsh-css':样式模块,
            'aria-haspopup':'menu',
            'aria-label':'更多打开方式',
            'aria-expanded':'true' if 菜单开 and not 禁用 else 'false',
            '被点击时':点击,
        }
        if 禁用:
            属性['disabled']=True
        if 文件紧凑:
            属性['data-open-path-more']=''
        super().__init__(属性,具名图标.下chevron14({'size':箭头尺寸}))
