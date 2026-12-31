'文件名在前，目录在后。空间不够时目录先缩短'
from __future__ import annotations
lazy from pywebbridge.元素 import span
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..样式_文件标签 import 所有样式,样式模块

__all__=['文件标签']


def 拆路径(路径:str)->tuple:
    '文件名和它前面的目录'
    斜杠=路径.rfind('/')
    if 斜杠<0:
        return 路径,''
    return 路径[斜杠+1:],路径[:斜杠]


class 文件标签(组件):
    '悬停时用标题给出完整路径。重命名给出新旧两条'
    __样式表__=所有样式

    def 取路径(自身)->tuple:
        '这一轮的路径与上一轮路径'
        return 自身.属性.get('path') or '',自身.属性.get('previousPath')

    def 渲染(自身)->object:
        '文件名保持原宽，目录只占剩下的空间'
        路径,先前=自身.取路径()
        标题=路径 if not isinstance(先前,str) else 先前+' → '+路径
        文件名,目录=拆路径(路径)
        子=[span({'data-dsh-css':样式模块,'class':'name'},文件名)]
        if 目录!='':
            子.append(span({'data-dsh-css':样式模块,'class':'directory'},目录))
        return span({
            'data-dsh-css':样式模块,'class':'label','title':标题,
        },span({'data-dsh-css':样式模块,'class':'parts'},*子))
