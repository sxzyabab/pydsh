'变更请求页签上的标题'
from __future__ import annotations
from pywebbridge.元素 import span,text
from ....客户端.ui_基础界面组件 import 组件
from ..样式_代码托管页 import 所有样式,样式模块

__all__=['页签标题']


class 页签标题(组件):
    '图标和“变更请求”'
    __样式表__=所有样式

    def 渲染(自身)->object:
        '页签名是唯一内容，样式模块跟着模板走'
        return span({'class':'titleText','data-dsh-css':样式模块},text('变更请求'))
