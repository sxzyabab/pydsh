from __future__ import annotations
lazy from pywebbridge.元素 import span,text
lazy from ...ui_基础界面组件 import 文件类型字形,文件类型分类
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_侧边栏_右侧 import 页签变了
lazy from ..样式_文本预览 import 样式模块,所有样式

__all__=['文本标题','样式模块','所有样式']

def 标题名(属性:dict)->str:
    '打开时记下的名字'
    信息=属性['页签'].读()
    return 信息['tab']['title']

class 文本标题(组件):
    '标签页和浮动面板标题：类型图标加打开时记下的名字'
    __样式表__=所有样式
    必需份额=('页签',)
    __监听事件__=(页签变了,)#这张签变了就重算

    def 渲染(自身)->object:
        '类型字形与标题文字'
        名=标题名(自身.属性)
        图=文件类型字形(类别=文件类型分类.分类文件类型(名),尺寸=16,附加类='titleIcon',样式模块=样式模块)
        return span({},图,text(名))
