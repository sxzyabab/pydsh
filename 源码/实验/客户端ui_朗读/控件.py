'''回复动作条上的朗读控件：空闲是一只喇叭，点下去到出声之间是四根脉动条，出声之后是移动的波形。

控件只交描述，事件写在描述的属性里，不自己碰节点。
'''
from __future__ import annotations
from collections.abc import Callable as 可调用
from pywebbridge.元素 import button,i,span
from ...客户端.ui_基础界面组件 import 描边图标工具,常规描边
from .样式_朗读 import 样式模块

__all__=['描述控件','喇叭画稿','脉动条','波形条','空壳','警告路径']

喇叭路径=[
    'M2 5H4.1L7.47 1.88C7.77 1.6 8.2 1.8 8.2 2.2V13.8C8.2 14.2 7.77 14.4 7.47 14.12L4.1 11H2C1.72 11 1.5 10.78 1.5 10.5V5.5C1.5 5.22 1.72 5 2 5Z',
    'M10.46 5.91C11.91 6.93 11.91 9.07 10.46 10.09',
    'M12.01 3.7C15 5.79 15 10.21 12.01 12.3',
]#上游图标集的喇叭描边画稿，共享图标表里没有这一只

警告路径=[
    'M8 14.5C11.5899 14.5 14.5 11.5899 14.5 8C14.5 4.41015 11.5899 1.5 8 1.5C4.41015 1.5 1.5 4.41015 1.5 8C1.5 11.5899 4.41015 14.5 8 14.5Z',
    'M8 4.29199V9.79199',
    'M8 10.708V11.708',
]#上游的警告圈，朗读提示与试听失败共用


def 喇叭画稿(边长:int=16)->object:
    '空闲态的喇叭。描边随 currentColor，尺寸由调用方给'
    return 描边图标工具.画描边({'size':边长},'0 0 16 16',喇叭路径,16,常规描边)


def 脉动条()->object:
    '等待出声：四根脉动条，动画延迟写在样式里'
    return span({'class':'loading','data-dsh-css':样式模块,'aria-hidden':'true'},
        i({}),i({}),i({}),i({}))


def 波形条()->object:
    '正在出声：五根移动的波形'
    return span({'class':'playing','data-dsh-css':样式模块,'aria-hidden':'true'},
        i({}),i({}),i({}),i({}),i({}))


def 空壳()->object:
    '没有按钮时也要交一棵描述，交给一个不占布局的壳'
    return span({'style':'display:contents'})


def 描述控件(阶段:str|None,空闲名:str,忙碌名:str,按下:可调用,禁用:bool=False)->object:
    '按阶段画出这颗按钮；可访问名就是下一次点击会做的事'
    动作名=空闲名 if 阶段 is None else 忙碌名
    属性={
        'type':'button',
        'class':'action',
        'data-dsh-css':样式模块,
        'aria-label':动作名,
        'title':动作名,
        'data-read-aloud':'idle' if 阶段 is None else 阶段,
        '被点击时':按下,
    }
    if 禁用:
        属性['disabled']=True
    if 阶段 is None:
        return button(属性,喇叭画稿())
    if 阶段=='loading':
        return button(属性,脉动条())
    return button(属性,波形条())
