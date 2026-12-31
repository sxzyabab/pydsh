'设置对话框上两处只读浮层的共用件：面板几何与整棵浮层描述'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,h2
lazy from ..ui_基础界面组件 import 描边图标集
lazy from .样式_预设浮层 import 样式模块,所有样式 as 浮层样式表

__all__=[
    '样式模块标识','样式模块','浮层样式表','查看器面板类','帮助面板类',
    '关闭文字','浮层',
]

样式模块标识='预设浮层几何'
查看器面板类='viewerDialog'
帮助面板类='helpDialog'
关闭文字='关闭'


class 浮层(div):
    '遮罩加面板的整棵描述。面板类名是 dialog 加调用方给的面板变体类，data-dsh-css 固定本模块'

    def __init__(自身,标题:str,内容:object,关闭:可调用,面板类:str):
        面板子节点=[]
        if 标题!='':
            关闭按钮=button({
                'type':'button','class':'close','data-dsh-css':样式模块,
                'aria-label':关闭文字,'被点击时':关闭,
            },描边图标集.关闭描边({'size':18}))
            面板子节点.append(div({'class':'header','data-dsh-css':样式模块},
                h2({'class':'title','data-dsh-css':样式模块},标题),
                关闭按钮))
        面板子节点.append(div({'class':'content','data-dsh-css':样式模块},内容))
        super().__init__({
            'class':'root','data-dsh-css':样式模块,'role':'presentation',
        },
            div({'class':'mask','data-dsh-css':样式模块,'aria-hidden':'true','被点击时':关闭}),
            div({
                'class':'dialog '+面板类,'data-dsh-css':样式模块,'role':'dialog','aria-modal':'true',
                'aria-label':关闭文字 if 标题=='' else 标题,
            },*面板子节点),
        )
