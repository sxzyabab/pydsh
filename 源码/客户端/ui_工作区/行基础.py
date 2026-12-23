'行共用的状态条、可滚动标题与菜单行'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类
from pywebbridge.元素 import button,span,text
from ..ui_基础界面组件 import 文本度量工具
from ..ui_基础界面组件 import 状态点标记
from ..ui_基础界面组件 import 组件
from ..ui_基础界面组件 import 菜单样式模块
from .样式_行 import 样式模块
if 仅类型检查:
    from pywebbridge import JavaScript对象
    from pywebbridge.元素 import 元素

__all__=[
    '状态条目','状态点组','滚动标题','菜单行',
    '展示标题','时间标签','会话状态列','行半',
]


@数据类(frozen=True)
class 状态条目:
    '一条行状态。紧凑标签存在时它顶替时间列'
    状态:str
    标签:str
    紧凑标签:str|None


class 状态点组(span):
    '行首的状态点组：一颗主状态点，后面跟整列的隐藏标签'
    def __init__(自身,状态列:tuple):
        '第一条状态决定那颗点，整列每条各出一只隐藏标签'
        子=[状态点标记(状态=状态列[0].状态)]
        for 状态 in 状态列:
            子.append(span({
                'class':['visuallyHidden'],'data-dsh-css':样式模块,
            },状态.标签))
        super().__init__({},*子)


@数据类(frozen=True)
class 滚动标题规格:
    '可滚动标题的只读形状'
    文字:str
    类名:str
    双击:object


def 读滚动标题规格(属性:dict)->滚动标题规格:
    'text 缺席是空串，class 缺席是 title，onDoubleClick 缺席不响应双击'
    if type(属性) is not dict:
        raise TypeError('滚动标题份额必须是 dict')
    文=属性.get('text')
    类名=属性.get('class')
    return 滚动标题规格(
        文字='' if 文 is None else str(文),
        类名='title' if 类名 is None else str(类名),
        双击=属性.get('onDoubleClick'),
    )


class 滚动标题(组件):
    '标题文字。悬停滚动要读自己的节点宽度，这一轮没有这条通路'

    def 渲染(自身)->元素:
        '这一轮的标题文字与双击'
        规格=读滚动标题规格(自身.属性)
        return span({
            'class':规格.类名,
            'data-dsh-css':样式模块,
            'data-title':'',
            '被双击时':自身.双击时,
        },text(规格.文字))

    def 双击时(自身,事件:JavaScript对象):
        '交给行判断空白行与冒泡'
        回调=读滚动标题规格(自身.属性).双击
        if 回调 is not None:
            回调(事件)


def 展示标题(节点:dict)->str:
    '空白行显示新会话，空标题显示未命名'
    if 节点.get('blank') is True:
        return '新会话'
    return 节点.get('title') or '未命名'


def 菜单行(文字:str,图标描述:object,回调:可调用,危险:bool=False)->元素:
    '菜单里的一行按钮。图标描述可空，回调写进属性一次挂好'
    类列=['菜单项']+(['菜单危险'] if 危险 else [])
    子=[] if 图标描述 is None else [图标描述]
    子.append(span({},文字))
    return button({
        'type':'button','role':'menuitem','class':' '.join(类列),
        'data-dsh-css':菜单样式模块,'被点击时':回调,
    },*子)


def 时间标签(更新于:object,现在:object)->str:
    '刚刚，或几分钟、小时、天'
    桶=文本度量工具.相对时间(更新于,现在)
    if 桶['unit']=='now':
        return '刚刚'
    表={'minutes':'分钟','hours':'小时','days':'天','months':'个月','years':'年'}
    return f"{桶['n']}{表[桶['unit']]}"


def 会话状态列(节点:dict)->tuple:
    '待处理优先，然后是进行中，再是完成，最后是空闲'
    子数=节点.get('runningSubagentCount') or 0
    子状态=状态条目('ongoing',f'{子数} 个子智能体运行中',None) if 子数!=0 else None
    待处理=None
    种类=节点.get('pendingInteraction')
    if 种类=='approval':
        待处理=状态条目('warning','等待审批','待审批')
    elif 种类=='plan-review':
        待处理=状态条目('warning','计划待审','计划待审')
    elif 种类=='question':
        待处理=状态条目('warning','等待回答','待回答')
    elif 种类 is not None:
        raise RuntimeError('未知的待处理交互类型：'+str(种类))
    在跑=节点.get('running') is True
    未读=节点.get('completed') is True
    if 待处理 is not None:
        return (待处理,) if 子状态 is None else (待处理,子状态)
    if 在跑:
        主=状态条目('ongoing','进行中',None)
        return (主,) if 子状态 is None else (主,子状态)
    if 子状态 is not None:
        return (子状态,)
    if 未读:
        return (状态条目('done','已完成',None),)
    return (状态条目('idle','空闲',None),)


def 行半(事件:JavaScript对象)->str:
    '指针在行的上半还是下半'
    矩形=事件.currentTarget.getBoundingClientRect()
    return 'before' if 事件.clientY<矩形.top+矩形.height/2 else 'after'
