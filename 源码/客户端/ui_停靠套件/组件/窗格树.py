'停靠分割树。份额用 flex，分割条可以拖。拖动时只改格子样式，松手才记一条'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import div
lazy from ...ui_基础界面组件 import 组件
lazy from .窗格 import 标签面板
lazy from .渲染 import 停靠变了,类名,所有样式,样式模块
if 仅类型检查:
    from pywebbridge import 元素,JavaScript对象

__all__=['窗格树']

子标识前缀='树-'#子组件的标识就是它在树上的节点标识，父级按它取坑


class 分割条(div):
    '两层格子之间的分割条。按下时读当下那份回调，换份额不用重绑'
    def __init__(自身,分割标识:str,界:int,按下:可调用):
        '界是分割条左边那一格的序号，数据属性写成 分割标识:界'
        super().__init__({
            'class':'divider',
            'data-dsh-css':样式模块,
            'data-dockkit-divider':f'{分割标识}:{界}',
            '指针按下时':按下,
        })


class 窗格树(组件):
    '画出一个分割或一块窗格，以及它下面的全部'
    __样式表__=所有样式
    __监听事件__=(停靠变了,)#布局快照变了就换这一棵

    def 子组件(自身)->tuple:
        '窗格的格、分割的每个子节点，各占一个坑'
        状态=自身.属性['state']
        节点=状态['nodes'][自身.属性['nodeId']]
        if 节点['kind']=='pane':
            return (('格',标签面板,{
                'state':状态,
                'pane':节点,
                'callbacks':自身.属性['callbacks'],
            }),)
        声明=[]
        for 子标识 in 节点['children']:
            声明.append((子标识前缀+子标识,窗格树,{
                'state':状态,
                'nodeId':子标识,
                'callbacks':自身.属性['callbacks'],
            }))
        return tuple(声明)

    def 渲染(自身)->元素:
        '窗格交一个格子；分割按这一层份额把子坑与分割条排开'
        状态=自身.属性['state']
        节点=状态['nodes'][自身.属性['nodeId']]
        if 节点['kind']=='pane':
            return div({'class':'tabLayout','data-dsh-css':样式模块,
                'style':{'grid-template-columns':'minmax(0, 1fr)'}},自身.取坑('格'))
        子=[]
        for 序号,子标识 in enumerate(节点['children']):
            if 序号>0:
                子.append(分割条(节点['id'],序号-1,自身.分割按下(节点['id'],序号-1)))
            子.append(div({'class':'splitCell','data-dsh-css':样式模块,
                'data-dockkit-cell':f'{节点["id"]}:{序号}',
                'style':{'flex-basis':'0','flex-grow':str(节点['sizes'][序号])}},
                自身.取坑(子标识前缀+子标识)))
        return div({
            'class':类名('split',节点['axis']=='row' and 'splitRow',
                节点['axis']!='row' and 'splitColumn'),
            'data-dsh-css':样式模块,
            'data-dockkit-split':节点['id'],
        },*子)

    def 分割按下(自身,分割标识:str,界:int)->可调用:
        '分割条这一轮的处理函数。按下时读当下那份回调，换份额不用重绑'
        def 按下(事件:JavaScript对象):
            '分割条按下交给表面'
            自身.属性['callbacks']['onDividerPressed'](分割标识,界,事件)
        return 按下
