'向导正文。链上有人接走就用那一页，否则画出入口'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,kbd,span
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_通用设置 import 快捷键变了
lazy from ..约定.槽位 import 席名右侧向导,席名右侧向导条目
lazy from ..状态.存储 import 页签变了
lazy from .标签注册表 import 类型表变了
lazy from .向导标题 import 罗盘字形,立方字形
lazy from .向导.样式_向导体 import 样式模块,所有样式
if 仅类型检查:
    from .标签域 import 页签动作

__all__=[
    '向导体','入口盒','出厂向导','向导规格','向导入口',
    '读向导规格','计算入口图标','样式模块','所有样式',
]
描述上限=4


@数据类(frozen=True)
class 向导入口:
    '一条向导入口。标题、说明与快捷键都是这一轮读到的值'
    标识:object=None
    种类:str=''
    供应商:object=None
    标题:str=''
    说明:str|None=None
    图标:object=None
    快捷键:tuple=()
    快捷无障碍:str|None=None


@数据类(frozen=True)
class 向导规格:
    '一轮向导正文的只读形状。渲染只读这里'
    条目列:tuple=()
    写出说明:bool=False


def 读快捷键(入口:dict,快捷表:list|tuple)->tuple:
    'commandId 对上的那条快捷键。缺席时是空键表与没有无障碍串'
    命令=None
    if 'commandId' in 入口:
        命令=入口['commandId']
    if 命令 is None:
        return (),None
    for 行 in 快捷表:
        if type(行) is dict and 行.get('id')==命令:
            键=()
            if 'keys' in 行 and type(行['keys']) in (list,tuple):
                键=tuple(行['keys'])
            无障碍=None
            if 行.get('aria') is not None:
                无障碍=str(行['aria'])
            return 键,无障碍
    return (),None


def 读入口(入口:object,写出说明:bool,快捷表:list|tuple)->向导入口:
    '一条入口。标题由可调用的 title 读，说明只在写出说明时读'
    if type(入口) is not dict:
        raise TypeError('向导入口必须是 dict')
    标识=None
    if 'id' in 入口:
        标识=入口['id']
    种类=''
    if 入口.get('kind') is not None:
        种类=str(入口['kind'])
    供应商=None
    if 'providerId' in 入口:
        供应商=入口['providerId']
    标题=''
    if 'title' in 入口 and callable(入口['title']):
        标题=str(入口['title']())
    说明=None
    if 写出说明 and 'description' in 入口 and callable(入口['description']):
        说明=str(入口['description']())
    图标=None
    if 'icon' in 入口:
        图标=入口['icon']
    键,无障碍=读快捷键(入口,快捷表)
    return 向导入口(
        标识=标识,种类=种类,供应商=供应商,标题=标题,说明=说明,
        图标=图标,快捷键=键,快捷无障碍=无障碍,
    )


def 读向导规格(属性:object)->向导规格:
    '外部协议只在这里读一次。标签表或快捷键交出的不是 list 或 tuple 就抛 TypeError。'
    if type(属性) is not dict:
        raise TypeError('向导体份额必须是 dict')
    原文=属性['标签表'].向导()
    if type(原文) not in (list,tuple):
        raise TypeError('向导入口读取必须交出 list 或 tuple')
    快捷表=属性['快捷键'].读目录()
    if type(快捷表) not in (list,tuple):
        raise TypeError('快捷键读取必须交出 list 或 tuple')
    写出说明=len(原文)<=描述上限
    条目列=[]
    for 入口 in 原文:
        条目列.append(读入口(入口,写出说明,快捷表))
    return 向导规格(条目列=tuple(条目列),写出说明=写出说明)


def 计算入口图标(图标:object,尺寸:int,类名:str|None)->object:
    '入口自带的图标按尺寸和类名调用。缺席时用立方字形占位'
    if 图标 is None:
        return 立方字形(尺寸,类名)
    if callable(图标):
        return 图标(尺寸,类名)
    return 图标


class 入口盒(button):
    '一个入口：图标、标题，名单短的时候还有说明。纯描述，直接放进树里'

    def __init__(自身,入口:向导入口,选中:可调用):
        '点下时才读那张签的动作，所以 选中 收的是一条入口'
        说明=入口.说明
        尺寸=22 if 说明 is None else 26
        图=计算入口图标(入口.图标,尺寸,'placeholderInk' if 入口.图标 is None else None)
        文子=[span({'class':'entryTitle','data-dsh-css':样式模块},入口.标题)]
        if 说明 is not None:
            文子.append(span({'class':'entryDescription','data-dsh-css':样式模块},说明))
        子=[
            span({'class':'entryIcon','data-dsh-css':样式模块},图),
            span({'class':'entryText','data-dsh-css':样式模块},*文子),
        ]
        if len(入口.快捷键)>0:
            键帽=[]
            for 键 in 入口.快捷键:
                键帽.append(kbd({},str(键)))
            子.append(span({},*键帽))
        属性={
            'type':'button',
            'class':'entry',
            'data-dsh-css':样式模块,
            'data-sidebar-right-guide-entry':入口.种类,
            '被点击时':选中,
        }
        if 入口.快捷无障碍 is not None:
            属性['aria-keyshortcuts']=入口.快捷无障碍
        super().__init__(属性,*子)


class 出厂向导(组件):
    '罗盘下面一列入口。入口格由向导体造好交进来'
    __样式表__=所有样式
    必需份额=('格列',)

    def 渲染(自身)->object:
        '罗盘在前，入口格按这一轮的名单摆'
        格列=自身.属性['格列']
        块=[span({
            'class':'hero',
            'data-dsh-css':样式模块,
            'aria-hidden':'true',
        },罗盘字形(56))]
        for 格 in 格列:
            块.append(格)
        return div({
            'class':'guide',
            'data-dsh-css':样式模块,
            'data-sidebar-right-guide':'',
        },*块)


class 向导体(组件):
    '链槽优先。没有人接就画出厂向导'
    __样式表__=所有样式
    必需份额=('标签表','快捷键','页签')
    __监听事件__=(类型表变了,快捷键变了,页签变了)#入口名单、快捷键或这张签变了就重铺

    def __init__(自身,属性:dict):
        '只记份额、派生出的入口格与链盒'
        super().__init__(属性)
        自身.规格=None
        自身.格列=None
        自身.链盒=None

    def 子组件(自身)->tuple:
        '出厂向导那一坑。链槽接走时它仍建着，只是不出现在描述里'
        自身.同步入口()
        return (('向导',出厂向导,{'格列':自身.格列}),)

    def 同步入口(自身):
        '份额重读一次。名单变了才重铺入口格'
        规格=读向导规格(自身.属性)
        if 规格!=自身.规格:
            自身.规格=规格
            自身.格列=None
        if 自身.格列 is None:
            自身.格列=自身.铺入口()

    def 铺入口(自身)->tuple:
        '每条入口要么走条目槽，要么用内置入口盒'
        画槽=自身.属性.get('renderSlot')
        格列=[]
        for 入口 in 自身.规格.条目列:
            内=入口盒(入口,自身.选中回调(入口))
            if callable(画槽):
                拥有={
                    'entryId':入口.标识,
                    'kind':入口.种类,
                    'title':入口.标题,
                    '页签':自身.属性['页签'],
                }
                if 入口.说明 is not None:
                    拥有['description']=入口.说明
                内容=画槽(席名右侧向导条目,拥有,{
                    'entryKey':入口.供应商,
                    'fallback':内,
                })
                if 内容 is not None:
                    内=内容
            格列.append(div({
                'class':'entryCell',
                'data-dsh-css':样式模块,
            },内))
        return tuple(格列)

    def 选中回调(自身,入口:向导入口)->可调用:
        '点的时候再读这张签的动作，名单没变也不会拿旧的'
        def 选中(_事件:object=None):
            动作=自身.取动作()
            if 动作 is not None:
                动作.打开标签(入口.种类,{'replaceTab':True})
        return 选中

    def 取动作(自身)->页签动作|None:
        '这张签现在的动作。信息里读不出就没有'
        信息=自身.属性['页签'].读()
        if type(信息) is not dict or 'tab' not in 信息:
            return None
        签=信息['tab']
        if type(签) is not dict or 'actions' not in 签:
            return None
        return 签['actions']

    def 取链(自身,回退:object)->object|None:
        '链槽只画一次。没有链接口就交回 None'
        画链=自身.属性.get('renderSlotChain')
        if callable(画链) is False:
            return None
        return 画链(席名右侧向导,{
            '页签':自身.属性['页签'],
        },{
            'fallback':回退,
        })

    def 渲染(自身)->object:
        '链槽接走时只留它；没人接就用出厂向导的坑'
        自身.同步入口()
        if 自身.链盒 is None:
            自身.链盒=自身.取链(自身.取坑('向导'))
        if 自身.链盒 is not None:
            return span({'style':'display:contents'},自身.链盒)
        return span({'style':'display:contents'},自身.取坑('向导'))
