'锚定选择器面板。位置由 CSS 锚点算，开合由调用方决定'
from __future__ import annotations
lazy from pywebbridge.元素 import div
lazy from ...ui_基础界面组件 import 摆位规格
lazy from ..样式_选择器弹出 import 样式模块,所有样式

__all__=['选择器面板','样式模块','所有样式']

def 挡住(事件:object):
    '面板里的点击不冒到打开它的行'
    事件.stopPropagation()

class 选择器面板(div):
    '面板本体。锚名由调用方挂在触发钮上，这里只按它摆位'
    def __init__(自身,锚名:str,标签:str,内容类:str,内容模块:str,*子:object):
        '内容类决定内层那份样式模块，锚名决定固定定位参考哪一颗钮'
        super().__init__({
            'class':'panel',
            'data-dsh-css':样式模块,
            'role':'dialog',
            'aria-label':标签,
            '指针按下时':挡住,
        },div({'class':内容类,'data-dsh-css':内容模块},*子),
            样式=摆位规格(间隙=4,边距=12).定位样式(锚名))
