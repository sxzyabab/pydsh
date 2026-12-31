'标签标题：一行，放不下时右端直接裁掉'
from __future__ import annotations
lazy from pywebbridge.元素 import span
lazy from .渲染 import 样式模块

__all__=['标签标题']


class 标签标题(span):
    '一整棵标题说明。父组件一次建成，这里不建节点也不读页面'
    def __init__(自身,子节点:object|None,附加类:str|None=None,额外属性:dict|None=None):
        属性={
            'class':'tabTitle' if 附加类 in (None,'') else 'tabTitle '+附加类,
            'data-dsh-css':样式模块,
            'data-dockkit-tab-title':'',
        }
        if 额外属性 is not None:
            属性.update(额外属性)
        if 子节点 is None:
            super().__init__(属性)
        elif isinstance(子节点,(list,tuple)):
            super().__init__(属性,*子节点)
        else:
            super().__init__(属性,子节点)
