'分段控件：等宽分段与滑块。两套外观共用一套页签逻辑，每轮整棵换自己'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge import JavaScript对象
lazy from pywebbridge.元素 import button,div,span,text,元素
lazy from ..组件 import 组件
lazy from ..样式_分段控制 import 所有样式 as 分段控制样式表
lazy from ..样式_分段标签页 import 所有样式 as 分段标签页样式表

__all__=['分段控件','所有样式']

所有样式=(*分段控制样式表,*分段标签页样式表)

四向键=('ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Home','End')
两向键=('ArrowLeft','ArrowRight','Home','End')

@数据类(frozen=True)
class 分段外观:
    '一种分段外观的固定事实。上游 SegmentedControl 与 SegmentedTabs 只差这几项'
    模块:str
    根类:str
    四向走位:bool
    选中才回调:bool

    def 是走位键(自身,键名:str)->bool:
        '外观决定要不要认上下方向'
        if 自身.四向走位:
            return 键名 in 四向键
        return 键名 in 两向键

控制外观=分段外观(模块='segmented',根类='control',四向走位=True,选中才回调=True)
标签页外观=分段外观(模块='segmented-tabs',根类='tabs',四向走位=False,选中才回调=False)

@数据类(frozen=True)
class 分段条目:
    '缺席语义在从份额时定死，之后只读字段。'
    取值:object=None
    标签:str=''
    禁用:bool=False
    标识:str|None=None
    面板标识:str|None=None
    标题:str|None=None

    @classmethod
    def 从份额(类,原始条目:dict,根标识:str|None)->分段条目:
        '从一条外部份额读出条目。自带 id 优先，否则按根标识补页签与面板'
        if type(原始条目) is not dict:
            raise TypeError('分段的每一项必须是 dict')
        取值=原始条目.get('value')
        标签=原始条目.get('label')
        标签='' if 标签 is None else str(标签)
        禁用=bool(原始条目.get('disabled'))
        原标识=原始条目.get('id')
        if 原标识 is not None:
            标识=str(原标识)
        elif 根标识 is None:
            标识=None
        else:
            标识=f'{根标识}-{取值}'
        原面板=原始条目.get('panelId')
        if 原面板 is not None:
            面板标识=str(原面板)
        elif 根标识 is None:
            面板标识=None
        else:
            面板标识=f'{根标识}-{取值}-panel'
        原标题=原始条目.get('title')
        标题=None if 原标题 is None else str(原标题)
        return 类(取值=取值,标签=标签,禁用=禁用,标识=标识,面板标识=面板标识,标题=标题)

@数据类(frozen=True)
class 分段规格:
    '一轮要画的条目、选中项和外观。缺席语义在从份额里定死。'
    条目列:tuple=()
    选中序号:int=0
    外观:分段外观=控制外观
    禁用:bool=False
    无障碍名:str=''
    附加类:str|None=None
    当前取值:object=None
    变更:可调用|None=None

    @classmethod
    def 从份额(类,属性:dict)->分段规格:
        '把外部份额归一成规格。条目不是 dict、变体不认识时直接抛'
        #options 收成条目列，不是列表就抛
        原始列=属性.get('options')
        if 原始列 is None:
            原始列=()
        elif type(原始列) not in (list,tuple):
            raise TypeError('分段的 options 必须是 list 或 tuple')
        原根=属性.get('id')
        根标识=None if 原根 is None else str(原根)
        条目列=[]
        for 原始条目 in 原始列:
            条目列.append(分段条目.从份额(原始条目,根标识))
        #value 对上条目才改选中序号，否则停在 0
        当前取值=属性.get('value')
        选中序号=0
        for 序号,条目 in enumerate(条目列):
            if 条目.取值==当前取值:
                选中序号=序号
                break
        #变体只认 control 与 tabs，其余键按缺席收成默认
        变体=属性.get('variant')
        if 变体 is None:
            外观=控制外观
        elif 变体=='tabs':
            外观=标签页外观
        elif 变体=='control':
            外观=控制外观
        else:
            raise ValueError('分段变体只能是 control 或 tabs')
        原标签=属性.get('label')
        无障碍名='' if 原标签 is None else str(原标签)
        原类=属性.get('class')
        附加类=原类 if type(原类) is str and 原类!='' else None
        return 类(条目列=tuple(条目列),选中序号=选中序号,外观=外观,
            禁用=bool(属性.get('disabled')),无障碍名=无障碍名,附加类=附加类,
            当前取值=当前取值,变更=属性.get('onChange'))

    def 取下一条目序号(自身,起点:int,键名:str)->int|None:
        '走到下一个没禁用的段。Home、End 跳到两端，到头后循环'
        条目列=自身.条目列
        if 键名=='Home':
            for 序号,条目 in enumerate(条目列):
                if not 条目.禁用:
                    return 序号
            return None
        if 键名=='End':
            序号=len(条目列)-1
            while 序号>=0:
                if not 条目列[序号].禁用:
                    return 序号
                序号=序号-1
            return None
        if 起点<0 or 起点>=len(条目列):
            return None
        步进方向=1 if 键名 in ('ArrowRight','ArrowDown') else -1
        总数=len(条目列)
        偏移=1
        while 偏移<总数:
            下标=((起点+步进方向*偏移)%总数+总数)%总数
            if not 条目列[下标].禁用:
                return 下标
            偏移=偏移+1
        return None

class 分段指示条(span):
    '滑块。份数与序号用 CSS 变量交给样式表，值每轮重算'
    def __init__(自身,规格:分段规格):
        super().__init__({
            'class':'indicator',
            'data-dsh-css':规格.外观.模块,
            'aria-hidden':'true',
        },样式={
            '--dsh-segment-count':str(len(规格.条目列)),
            '--dsh-segment-index':str(规格.选中序号),
        })

class 分段页签(button):
    '一颗页签。两个回调按位置由调用方造好，描述里不读节点'
    def __init__(自身,规格:分段规格,条目:分段条目,序号:int,点击:可调用,按键:可调用):
        选中=序号==规格.选中序号
        根属性={
            'type':'button',
            'class':'tab',
            'data-dsh-css':规格.外观.模块,
            'role':'tab',
            'aria-selected':'true' if 选中 else 'false',
            'tabIndex':0 if 选中 else -1,
            '被点击时':点击,
            '键按下时':按键,
        }
        if 条目.标识 is not None:
            根属性['id']=条目.标识
        if 条目.面板标识 is not None:
            根属性['aria-controls']=条目.面板标识
        if 规格.禁用 or 条目.禁用:
            根属性['disabled']=True
        if 条目.标题 is not None:
            根属性['title']=条目.标题
        super().__init__(根属性,text(条目.标签))


class 分段控件(组件):
    '等宽分段。变体决定外观与走位键，整棵页签每轮重交'
    __样式表__=所有样式

    def 渲染(自身)->元素:
        '整棵 tablist。没有条目时只剩外壳'
        规格=分段规格.从份额(自身.属性)
        类名=规格.外观.根类
        if 规格.附加类 is not None:
            类名=类名+' '+规格.附加类
        根属性={
            'class':类名,
            'data-dsh-css':规格.外观.模块,
            'role':'tablist',
            'aria-label':规格.无障碍名,
        }
        页签列=[]
        if len(规格.条目列)>0:
            页签列.append(分段指示条(规格))
            for 序号,条目 in enumerate(规格.条目列):
                页签列.append(分段页签(规格,条目,序号,
                    点击=自身.点击_分段项(序号),按键=自身.按下本项(序号)))
        return div(根属性,*页签列)

    def 点击_分段项(自身,序号:int)->可调用:
        '这一颗页签的点击回调。桥把事件一并交来，闭包只收自己的序号'
        def 点击_页签(事件:JavaScript对象|None=None):
            '点到这一颗时转给控制器'
            return 自身.点击_条目(序号)
        return 点击_页签

    def 按下本项(自身,序号:int)->可调用:
        '这一颗页签的键盘回调。事件原样交给控制器'
        def 按下页签(事件:JavaScript对象):
            '按键落到这一颗时转给控制器'
            return 自身.按下条目(序号,事件)
        return 按下页签

    def 点击_条目(自身,序号:int):
        '点一段。禁用的段不回调；控制外观点已选中的段也不回调'
        规格=分段规格.从份额(自身.属性)
        if 序号>=len(规格.条目列) or 规格.变更 is None:
            return
        条目=规格.条目列[序号]
        if 规格.禁用 or 条目.禁用:
            return
        if 规格.外观.选中才回调 and 条目.取值==规格.当前取值:
            return
        规格.变更(条目.取值)

    def 按下条目(自身,序号:int,事件:JavaScript对象):
        '按外观的走位键走到下一个可用段'
        规格=分段规格.从份额(自身.属性)
        if not 规格.外观.是走位键(事件.key):
            return
        事件.preventDefault()
        事件.stopPropagation()
        目标=规格.取下一条目序号(序号,事件.key)
        if 目标 is None or 规格.变更 is None:
            return
        条目=规格.条目列[目标]
        if 规格.禁用 or 条目.禁用:
            return
        if 条目.取值==规格.当前取值:
            return
        规格.变更(条目.取值)
