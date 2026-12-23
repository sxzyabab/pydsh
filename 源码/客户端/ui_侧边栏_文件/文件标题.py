from __future__ import annotations
from pywebbridge.元素 import button,span,元素
from ..ui_基础界面组件 import 文件类型字形
from ..ui_基础界面组件 import 组件
from ..ui_侧边栏_右侧 import 页签变了
from .样式_文件体 import 样式模块,所有样式

__all__=['文件标题','挂上文件标题','样式模块','所有样式']


class 文件标题(组件):
    '标签页和浮动面板头部：文件夹图标加标签标题'
    __样式表__=所有样式
    必需份额=('页签',)
    __监听事件__=(页签变了,)#页签标题变了就重算

    def 渲染(自身)->元素:
        '文件夹字形与标题文字。根不产生额外盒子'
        信息=自身.属性['页签'].读()
        签=信息['tab']
        标题=签['title'] if isinstance(签,dict) else 签.title
        文='' if 标题 is None else str(标题)
        图=文件类型字形(类别='folder',尺寸=16,附加类='titleIcon')
        图.setAttribute('data-dsh-css',样式模块)
        return span({'data-dsh-css':样式模块,'style':'display:contents'},图,span({},文))


def 挂上文件标题(属性:dict)->文件标题:
    '槽位入口'
    return 文件标题(属性)
