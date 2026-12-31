'标签的上下文菜单与它底下那层收起点'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div
lazy from ...ui_基础界面组件 import 摆位规格
lazy from .渲染 import 样式模块
if 仅类型检查:
    from pywebbridge import JavaScript对象

__all__=['收条目','菜单遮罩','标签菜单']


def 收条目(附加:object|None)->list:
    '嵌入方附加项收成描述表。缺席、空串与假值都不算条目'
    if 附加 is None or 附加=='' or 附加 is False:
        return []
    if type(附加) in (list,tuple):
        return [项 for 项 in 附加 if 项 is not None and 项!='']
    return [附加]


class 菜单遮罩(div):
    '菜单下面那层透明收起点。点在它上面就算点在菜单外面'
    def __init__(自身,解散:可调用):
        def 点击(_事件:JavaScript对象):
            解散()

        super().__init__({'class':'menuVeil','data-dsh-css':样式模块,'指针按下时':点击})


class 标签菜单(div):
    '''贴在标签下面的菜单列。
    位置交给标签的 CSS 锚点，放不下时浏览器把列翻到另一侧。'''
    def __init__(自身,锚名:str,标签表:dict,可关:bool,附加:object|None,关闭:可调用):
        def 停(事件:JavaScript对象):
            '菜单上的按下与点击都不再交给条带'
            事件.stopPropagation()

        def 点击_关闭按钮(事件:JavaScript对象):
            '关掉这张签'
            事件.stopPropagation()
            关闭()

        项列=[]
        if 可关:
            项列.append(button({
                'type':'button',
                'role':'menuitem',
                'class':'menuItem',
                'data-dsh-css':样式模块,
                'data-dockkit-menu-close':'',
                '被点击时':点击_关闭按钮,
            },标签表['closeTab']))
        项列.extend(收条目(附加))
        列样式=摆位规格(锚点侧='bottom',间隙=4,边距=12).定位样式(锚名)
        列样式['overflow-y']='auto'
        列样式['max-height']='calc(100dvh - 24px)'
        super().__init__({
            'class':'menu',
            'data-dsh-css':样式模块,
            'role':'menu',
            'data-dockkit-tab-menu':'',
            'data-menu-material':'translucent',
            '指针按下时':停,
            '被点击时':停,
            'style':列样式,
        },div({'aria-hidden':'true','class':'menuBackdrop','data-dsh-css':样式模块},
            样式={'position':'absolute','inset':'0','z-index':'-1','border-radius':'inherit',
                'background':'var(--dsw-menu-surface-fill)',
                'backdrop-filter':'var(--dsw-menu-backdrop-filter)','pointer-events':'none'}),
            *项列)
