'轨迹轮次：粘性头加正文'
from __future__ import annotations
lazy from pywebbridge.元素 import div,section
lazy from ...ui_基础界面组件 import 组件
lazy from .轨迹轮次头 import 轨迹轮次头#粘性头
lazy from .样式_轨迹轮次 import 样式模块,所有样式

__all__=['轨迹轮次','样式模块','所有样式']


class 轨迹轮次(组件):
    '粘性头加正文'
    __样式表__=所有样式

    def 子组件(自身)->tuple:
        '粘性头只吃轮次号'
        return (('头',轨迹轮次头,{'turn':自身.属性.get('turn') or 1}),)

    def 渲染(自身)->object:
        '头在上，正文在下'
        正文=[]
        for 子项 in 自身.属性.get('children') or []:
            if 子项 is not None:
                正文.append(子项)
        return section({
            'class':'root',
            'data-dsh-css':样式模块,
            'data-turn':str(自身.属性.get('turn') or 1),
        },自身.取坑('头'),div({'class':'body','data-dsh-css':样式模块},*正文))
