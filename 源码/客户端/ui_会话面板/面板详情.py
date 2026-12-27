'悬停卡里一行的详情：标题、次行、状态与度量'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from pywebbridge.元素 import div,span,text
from ..ui_基础界面组件 import 组件
from ..ui_基础界面组件 import 状态点标记
from ..ui_基础界面组件 import 具名图标,描边图标工具,常规描边
from .样式_面板详情 import 样式模块,所有样式

__all__=['面板详情','详情规格','状态规格','度量规格','读详情规格','样式模块','所有样式']


def 图标时钟(属性:dict|None=None)->object:
    '时长度量'
    return 描边图标工具.描边图标(属性,'0 0 16 16',[
        'M8 14.5C11.5899 14.5 14.5 11.5899 14.5 8C14.5 4.41015 11.5899 1.5 8 1.5C4.41015 1.5 1.5 4.41015 1.5 8C1.5 11.5899 4.41015 14.5 8 14.5Z',
        'M8 4.5V8.5L10.5 10',
    ],14,常规描边)


度量图标=frozendict({
    'tokens':具名图标.数据16,
    'duration':图标时钟,
})


@数据类(frozen=True)
class 状态规格:
    '状态点与状态文字。state 缺席按 idle，label 缺席是空串'
    状态名:str
    标签:str


@数据类(frozen=True)
class 度量规格:
    '一条度量。kind 决定图标，认不出的种类只画文字'
    度量种类:str
    标签:str


@数据类(frozen=True)
class 详情规格:
    '悬停卡正文这一轮要画的东西。渲染只读这里'
    标题:object
    行列:tuple
    状态:object
    度量:tuple


def 读状态(源:object)->状态规格:
    '''状态份额收成规格。
    源不是 dict 时抛 TypeError；state 缺席或为 None 时是 idle；
    label 缺席或为 None 时是空串。
    '''
    if type(源) is not dict:
        raise TypeError('面板详情的 status 必须是 dict')
    态=源.get('state')
    if 态 is None:
        态='idle'
    标签=''
    if 源.get('label') is not None:
        标签=str(源['label'])
    return 状态规格(状态名=态,标签=标签)


def 读度量(源:object)->度量规格:
    '''一条度量收成规格。
    源不是 dict 时抛 TypeError；kind 缺席时是空串；
    label 缺席或为 None 时是空串。
    '''
    if type(源) is not dict:
        raise TypeError('面板详情的每条事实必须是 dict')
    种=源.get('kind')
    if 种 is None:
        种=''
    标签=''
    if 源.get('label') is not None:
        标签=str(源['label'])
    return 度量规格(度量种类=种,标签=标签)


def 读详情规格(属性:dict)->详情规格:
    '''外部份额只在这里读一次。
    title 缺席或为 None 时没有标题，否则转成字符串。
    lines 缺席或为 None 时是空元组；不是 list 或 tuple 就抛 TypeError。
    status 缺席或为 None 时没有状态；不是 dict 就抛 TypeError。
    facts 缺席或为 None 时是空元组；不是 list 或 tuple 就抛 TypeError。
    '''
    标题=属性.get('title')
    if 标题 is not None:
        标题=str(标题)
    原始行=属性.get('lines')
    if 原始行 == None:
        行列=()
    elif type(原始行) in (list,tuple):
        行列=tuple(原始行)
    else:
        raise TypeError('面板详情的 lines 必须是 list 或 tuple')
    状态=None
    if 属性.get('status') is not None:
        状态=读状态(属性['status'])
    原始度量=属性.get('facts')
    if 原始度量 == None:
        度量=()
    elif type(原始度量) in (list,tuple):
        度量列=[]
        for 项 in 原始度量:
            度量列.append(读度量(项))
        度量=tuple(度量列)
    else:
        raise TypeError('面板详情的 facts 必须是 list 或 tuple')
    return 详情规格(标题=标题,行列=行列,状态=状态,度量=度量)


class 面板详情(组件):
    '工厂 conversation.session.panel.details：标题、次行、状态与度量'
    __样式表__=所有样式

    def 渲染(自身)->object:
        '标题、逐行次文、状态和度量。缺席的段落不画'
        规格=读详情规格(自身.属性)
        子=[]
        if 规格.标题 != None:
            子.append(div({'class':'title','data-dsh-css':样式模块},
                text(规格.标题)))
        for 行 in 规格.行列:
            if type(行) is str:
                子.append(div({'class':'line','data-dsh-css':样式模块},
                    text(行)))
            else:
                子.append(div({'class':'line','data-dsh-css':样式模块},行))
        if 规格.状态 != None:
            状态子=[状态点标记(状态=规格.状态.状态名),
                span({},text(规格.状态.标签))]
            子.append(div({'class':'status','data-dsh-css':样式模块},*状态子))
        if len(规格.度量)>0:
            度量子=[]
            for 事实 in 规格.度量:
                度量子.append(自身.计算度量(事实))
            子.append(div({'class':'facts','data-dsh-css':样式模块},*度量子))
        return div({
            'class':'details',
            'data-dsh-css':样式模块,
            'data-session-panel-details':'',
        },*子)

    def 计算度量(自身,事实:度量规格)->object:
        '一条度量：种类图标在前，文字在后。认不出的种类只留文字'
        槽属性={
            'class':'factIcon',
            'data-dsh-css':样式模块,
            'aria-hidden':'true',
        }
        if 事实.度量种类 in 度量图标:
            图标槽=span(槽属性,度量图标[事实.度量种类]({}))
        else:
            图标槽=span(槽属性)
        return span({
            'class':'fact',
            'data-dsh-css':样式模块,
            'data-fact':事实.度量种类,
        },图标槽,text(事实.标签))
