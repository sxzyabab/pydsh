'右栏席：一席面板，正文和标题交给已登记的类型'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import div
lazy from ...ui_基础界面组件 import 组件
lazy from ..状态.存储 import 页签变了
lazy from ..标签.标签注册表 import 类型表变了
lazy from ...ui_通用设置 import 快捷键变了
lazy from .侧栏面板 import 停靠意图,侧栏面板,读面板规格
if 仅类型检查:
    from .侧栏面板 import 面板规格

__all__=['右栏席','停靠意图']


class 右栏席(组件):
    '这一会话的面板。没有表面时这一席什么都不画'
    必需份额=('会话标识','存储','右栏存储','快捷键','标签表')
    __监听事件__=(页签变了,快捷键变了,类型表变了)#存储、快捷键和类型变了就重算

    def 读规格(自身)->面板规格:
        '这一轮的份额。每次调用都按当前份额重算'
        return 读面板规格(自身.属性)

    def 子组件(自身)->tuple:
        '有表面才交面板这一格'
        规格=自身.读规格()
        if 规格.表面 is None:
            return ()
        return (('面板',侧栏面板,{'面板规格':规格}),)

    def 渲染(自身)->object:
        '只放面板坑。席位只是锚，面板自己绝对定位，这一层不占布局'
        规格=自身.读规格()
        报自动=规格.报自动全屏
        if callable(报自动):
            报自动(规格.自动全屏)
        return div({'style':'display:contents'},自身.取坑('面板'))
