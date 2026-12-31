'整页引导表面。外壳固定铺满视口，舞台里的子项由调用方按这一轮状态给出'
from __future__ import annotations
lazy from pywebbridge.元素 import div
lazy from .样式_上手引导表面 import 样式模块,所有样式

__all__=['上手引导表面','所有样式']


class 上手引导表面(div):
    '整页遮罩：拖动条与舞台。位置与动画在样式表里，描述里只写这一轮的子项'

    def __init__(自身,子节点:object,退出:bool=False):
        if 子节点 is None:
            子列=()
        elif type(子节点) in (list,tuple):
            出=[]
            for 项 in 子节点:
                if 项 is not None:
                    出.append(项)
            子列=tuple(出)
        else:
            子列=(子节点,)
        super().__init__({
            'data-dsh-css':样式模块,
            'class':'onboardingOverlay',
            'role':'presentation',
            'data-exiting':'' if 退出 else None,
        },
            div({
                'data-dsh-css':样式模块,
                'class':'dragBand',
                'data-window-drag':'',
                'aria-hidden':'true',
            }),
            div({
                'data-dsh-css':样式模块,
                'class':'onboardingStage',
            },*子列),
        )
