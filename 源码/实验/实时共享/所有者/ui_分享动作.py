'会话头上的分享按钮。点开之后走 liveshareShares'
from __future__ import annotations
lazy from pywebbridge.元素 import button,text
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..样式_分享动作 import 样式模块,所有样式

__all__=['分享动作']


class 分享动作(组件):
    '所有者页的分享入口'
    __样式表__=所有样式

    def 渲染(自身)->object:
        '按钮文字。打开分享对话框的动作由注入方给，缺席时按钮只留名字'
        译函数=自身.属性.get('t')
        return button({
            'type':'button','class':'trigger','data-dsh-css':样式模块,
            '被点击时':自身.点击_分享按钮,
        },text(译函数('header.action') if callable(译函数) else '分享'))

    def 点击_分享按钮(自身,事件:object=None):
        '把这一轮的分享远程交给打开方'
        打开=自身.属性.get('onOpen')
        if callable(打开):
            打开(自身.属性.get('shares'))
