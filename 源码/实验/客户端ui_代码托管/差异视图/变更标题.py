'变更视图页签上的标题'
from __future__ import annotations
lazy from pywebbridge.元素 import span,text
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from .变更地址 import 解析变更地址,生成变更页标题
lazy from ..样式_变更页 import 所有样式,样式模块

__all__=['变更标题']


class 变更标题(组件):
    '按地址显示本地变更或带编号的变更'
    __样式表__=所有样式

    def 文本(自身)->str:
        '解析地址。解析不了就显示地址本身'
        属性=自身.属性
        地址=属性.get('address') or 属性.get('resource') or ''
        目标=解析变更地址(地址)
        if 目标 is None:
            return 地址
        return 生成变更页标题(目标['source'])

    def 渲染(自身)->object:
        '页签上的标题字'
        return span({'class':'titleText','data-dsh-css':样式模块},text(自身.文本()))
