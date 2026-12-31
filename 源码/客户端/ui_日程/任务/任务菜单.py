'任务页自己的下拉菜单。锚与列表同在根里，位置由 CSS 锚点算'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,span
lazy from ...ui_基础界面组件 import 描边图标集
lazy from ...ui_基础界面组件 import 摆位规格,锚名工具
lazy from ..样式_任务菜单 import 样式模块,所有样式

__all__=['任务菜单','菜单项','菜单分隔','菜单标题','样式模块','所有样式']


@数据类(frozen=True)
class 菜单项:
    '一行可点项。危险项换配色，禁用项不响应'
    标识:str
    标签:str
    禁用:bool=False
    危险:bool=False
    图标:object|None=None


@数据类(frozen=True)
class 菜单分隔:
    '两条菜单项之间的分组线'


@数据类(frozen=True)
class 菜单标题:
    '不可点的小标题'
    文本:str


class 任务菜单(span):
    '锚点旁边的一列。锚是一份元素描述，锚名写在它自己的样式上'

    def __init__(自身,锚:object,打开:bool,项列:list|tuple|None,列表类名:str|None=None,头:object|None=None,选中:str|None=None,onSelect:可调用|None=None,对齐:str='start'):
        '开合决定列表这一轮在不在，锚永远在。对齐是列表贴锚的哪一边'
        锚名=锚名工具.新锚名('任务菜单')
        锚.样式['锚点名称']=锚名
        子=[锚]
        if 打开 is True:
            子.append(自身.计算列表(锚名,对齐,列表类名,项列,头,选中,onSelect))
        super().__init__({'class':'root','data-dsh-css':样式模块},*子)

    def 计算列表(自身,锚名:str,对齐:str,列表类名:str|None,项列:list|tuple|None,头节点:object|None,选中:str|None,onSelect:可调用|None)->div:
        '按条目画出列表'
        #有头节点时先占一行；分隔、小标题和可点项分三种铺进视口
        类名='list scrollable'
        if isinstance(列表类名,str) and 列表类名!='':
            类名=类名+' '+列表类名
        行=[]
        if 头节点 != None:
            行.append(div({
                'class':'header',
                'data-dsh-css':样式模块,
                'role':'presentation',
            },头节点))
        视口子=[]
        for 条目 in 项列 or ():
            if isinstance(条目,菜单分隔):
                视口子.append(div({
                    'class':'separator',
                    'data-dsh-css':样式模块,
                    'role':'separator',
                }))
                continue
            if isinstance(条目,菜单标题):
                视口子.append(div({
                    'class':'label',
                    'data-dsh-css':样式模块,
                    'role':'presentation',
                },条目.文本))
                continue
            视口子.append(自身.计算一项(条目,选中,onSelect))
        行.append(div({
            'class':'viewport',
            'data-dsh-css':样式模块,
            'role':'presentation',
        },*视口子))
        return div({
            'class':类名,
            'data-dsh-css':样式模块,
            'role':'menu',
        },*行,样式=摆位规格(对齐=对齐,间隙=4,边距=12).定位样式(锚名))

    def 计算一项(自身,条目:菜单项,选中标识:str|None,onSelect:可调用|None)->div:
        '一行可点项。选中与危险只是类名，勾在尾部'
        钮类='item'
        if 条目.标识==选中标识:
            钮类=钮类+' selected'
        if 条目.危险:
            钮类=钮类+' danger'
        钮子=[]
        if 条目.图标 is not None:
            钮子.append(span({
                'class':'itemIcon',
                'data-dsh-css':样式模块,
            },条目.图标))
        钮子.append(span({
            'class':'itemLabel',
            'data-dsh-css':样式模块,
        },条目.标签))
        if 条目.标识==选中标识:
            钮子.append(描边图标集.勾描边({'class':'check'}))
        钮属性={
            'type':'button',
            'role':'menuitem',
            'class':钮类,
            'data-dsh-css':样式模块,
            '被点击时':自身.绑选中(onSelect,条目.标识),
        }
        if 条目.禁用:
            钮属性['disabled']=''
        return div({'class':'itemWrap','data-dsh-css':样式模块},button(钮属性,*钮子))

    def 绑选中(自身,onSelect:可调用|None,标识:str)->可调用:
        '每一行配一个只认自己标识的点击回调'
        def 点击_菜单项(事件:object|None=None):
            '选这一项。开合由业主在回调里改'
            if 事件 is not None:
                事件.stopPropagation()
            if callable(onSelect):
                onSelect(标识)
        return 点击_菜单项
