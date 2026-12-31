'文档读取和绘制时的等待状态。inline 时是一行小转圈'
from __future__ import annotations
lazy from pywebbridge.元素 import span
lazy from ...ui_基础界面组件 import 状态点标记
lazy from ...ui_基础界面组件 import 组件
lazy from ..样式_加载指示器 import 样式模块,所有样式

__all__=['加载指示器','加载描述','样式模块','所有样式']

def 加载参数(属性:dict)->tuple:
    '标签和是否紧凑'
    标签=属性.get('label')
    if 标签 is None:
        标签='文档渲染中...'
    return 标签,属性.get('inline')

def 加载描述(标签:str,紧凑:bool=False)->object:
    '一份等待状态的元素描述。父级要内联等待时直接用它'
    子=[状态点标记(状态='ongoing',边长=14 if 紧凑 else 28)]
    if not 紧凑:
        子.append(span({},标签))
    return span({
        'class':'loading inline' if 紧凑 else 'loading',
        'data-dsh-css':样式模块,
        'role':'status',
        'aria-label':标签,
        'data-document-loading':'',
    },*子)

class 加载指示器(组件):
    '文档读取和绘制时的等待状态。inline 时是一行小转圈'
    __样式表__=所有样式

    def 渲染(自身)->object:
        '转圈在前，非紧凑时再接标签'
        标签,紧凑=加载参数(自身.属性)
        return 加载描述(标签,紧凑 is True)
