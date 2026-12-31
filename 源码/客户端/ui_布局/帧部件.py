'帧上的拖柄与抽屉遮罩。只交出描述，按下之后的指针跟随由帧在文档上接住'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import div
lazy from .样式_应用帧 import 样式模块

__all__=['抽屉遮罩','拖柄']


class 抽屉遮罩(div):
    '抽屉开着时盖住内容。点它收起侧栏'

    def __init__(自身,点击遮罩:可调用):
        '''横坐标由样式按列宽变量给出，Python 不写位置。

        遮罩每轮都由帧重新交出，点击监听只认这一次。'''
        super().__init__({
            'class':'drawerMask',
            'data-dsh-css':样式模块,
            'data-sidebar-mask':'',
            'aria-hidden':'true',
            '被点击时':点击遮罩,
        })


class 格子(div):
    '一个格子。列表槽（覆盖层）交回的是一批盒，其余是一个盒或没有'

    def __init__(自身,类名:str,属性:dict,盒:object):
        格属性=dict(属性)
        格属性['class']=类名
        if 盒 == None:#槽里还没有条目，这一轮没有节点可放
            super().__init__(格属性)
            return
        if type(盒) in (list,tuple):
            super().__init__(格属性,*盒)
            return
        super().__init__(格属性,盒)


class 拖柄(div):
    '''一条拖柄。横坐标由样式按列宽变量给出，Python 不写位置。

    拖柄每轮都由帧重新交出，节点上的指针监听只认按下这一次，
    移动与松开挂在文档上，由帧自己摘。'''

    def __init__(自身,边:str,按下:可调用):
        super().__init__({
            'class':'handle',
            'data-dsh-css':样式模块,
            'data-side':边,
            '指针按下时':按下,
        })
