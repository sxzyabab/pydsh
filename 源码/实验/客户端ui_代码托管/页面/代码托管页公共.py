'代码托管页共用的样式与快照选择器'
from __future__ import annotations
lazy from pywebbridge.元素 import p
lazy from ..样式_代码托管页 import 所有样式,样式模块

__all__=['样式模块','所有样式','原样','空标题段']


class 空标题段(p):
    '空态的一句标题。没有仓库和没有变更请求共用'
    def __init__(自身,文本:str):
        '只有文字不同'
        super().__init__({'data-dsh-css':样式模块,'class':'emptyTitle'},文本)


def 原样(当前值:object)->object:
    '钩子选择器原样返回快照'
    return 当前值
