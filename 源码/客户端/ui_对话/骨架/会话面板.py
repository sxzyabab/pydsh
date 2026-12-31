'主栏里的会话占位：把 main.conversation 槽放进不占布局的根'
from __future__ import annotations
lazy from pywebbridge.元素 import div
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_渲染器 import 页面节点工具

__all__=['会话面板']


class 会话面板(组件):
    '根不占布局，会话根直接参与主栏。'
    必需份额=('renderSlot',)

    def 渲染(自身)->object:
        '主会话槽的节点，整批交给这个不占布局的根'
        return div({'style':'display:contents'},
            *页面节点工具.收集节点(自身.属性['renderSlot']('main.conversation',{})))
