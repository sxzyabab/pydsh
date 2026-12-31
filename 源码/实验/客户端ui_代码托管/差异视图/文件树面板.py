'较宽的变更面板旁边的同一棵目录树'
from __future__ import annotations
lazy from pywebbridge.元素 import aside
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from .变更文件 import 变更文件
lazy from ..样式_文件树面板 import 所有样式,样式模块

__all__=['文件树面板']


class 文件树面板(组件):
    '左侧、右侧或隐藏。宽度由份额给出'
    __样式表__=所有样式

    def 取位置(自身)->str:
        '位置缺省在左'
        return 自身.属性.get('position') or 'left'

    def 子组件(自身)->tuple:
        '目录树只有一棵，行由它自己排'
        return (('树',变更文件,{
            'files':自身.属性.get('files') or [],
            'selected':自身.属性.get('selected'),
            'onSelect':自身.属性.get('onSelect'),
        }),)

    def 渲染(自身)->object:
        '整栏就一棵目录树。位置定在根上，隐藏时不写宽度'
        位置=自身.取位置()
        宽度=自身.属性.get('width') or 240
        表={'data-dsh-css':样式模块,'class':'pane','data-position':位置}
        if 位置=='hidden':
            表['hidden']=''
        else:
            表['style']={'width':str(宽度)+'px'}
        子=[]
        坑=自身.取坑('树')
        if 坑 is not None:
            子.append(坑)
        return aside(表,*子)
