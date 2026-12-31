'通用设置那一列，子槽 settings.general.item 自己管理条目'
from __future__ import annotations
lazy from pywebbridge.元素 import div
lazy from ..ui_基础界面组件 import 组件
lazy from .样式_通用分区 import 样式模块,所有样式

__all__=['常规条目分区','所有样式']

子槽名='settings.general.item'


class 常规条目分区(组件):
    '通用设置这一列，里面是各功能登记的条目'
    __样式表__=所有样式
    必需份额=('renderSlot',)

    def 渲染(自身)->object:
        '一列。子槽出口是页面节点，直接放进这棵树；没有条目时是空列'
        槽=自身.属性['renderSlot'](子槽名,{})
        属性={'class':'section','data-dsh-css':样式模块}
        if 槽 is None:
            return div(属性)
        return div(属性,槽)
