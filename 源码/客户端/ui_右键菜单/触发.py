'右键与 Shift+F10 的手势。只交出描述属性，不建订阅'
from __future__ import annotations
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类

__all__=['创建菜单绑定','菜单位置']


@数据类(frozen=True)
class 菜单位置:
    '视口坐标，单位是 CSS 像素'
    横坐标:int|float
    纵坐标:int|float


def 创建菜单绑定(打开:可调用,仍在:可调用)->dict:
    '返回 getTriggerProps。打开收 (目标,位置)；目标可以是对象，也可以是出手势时再取的函数'
    def 取触发属性(目标:object,处理器:dict|None=None)->dict:
        '把右键与按键并进描述属性。已有处理器先跑，它 preventDefault 后不再打开'
        if 处理器 is None:
            处理器={}
        if 目标 is None:
            return 处理器
        已有右键=处理器['上下文菜单时'] if '上下文菜单时' in 处理器 else None
        已有按键=处理器['键按下时'] if '键按下时' in 处理器 else None

        def 展示(事件:object,横坐标:int|float,纵坐标:int|float):
            '捕获目标后再打开。插件已卸则不动'
            if 事件.defaultPrevented or not 仍在():
                return
            捕获=目标() if callable(目标) else 目标
            事件.preventDefault()
            事件.stopPropagation()
            当前=事件.currentTarget
            if 当前 != None and 当前.focus != None:
                当前.focus()
            打开(捕获,菜单位置(横坐标,纵坐标))

        def 右键(事件:object):
            '坐标为 0,0 时改用触发元素的下沿'
            if callable(已有右键):
                已有右键(事件)
            横坐标=事件.clientX
            纵坐标=事件.clientY
            if 横坐标==0 and 纵坐标==0:
                当前=事件.currentTarget
                if 当前 != None and 当前.getBoundingClientRect != None:
                    矩形=当前.getBoundingClientRect()
                    展示(事件,矩形.left,矩形.bottom)
                    return
            展示(事件,横坐标,纵坐标)

        def 按键(事件:object):
            'ContextMenu 或 Shift+F10。重复、组合输入、修饰键都不动'
            if callable(已有按键):
                已有按键(事件)
            if 事件.defaultPrevented or 事件.repeat:
                return
            原生=事件.nativeEvent
            if 原生 != None and 原生.isComposing:
                return
            if 事件.ctrlKey or 事件.altKey or 事件.metaKey:
                return
            键=事件.key
            if 键!='ContextMenu' and not (键=='F10' and 事件.shiftKey):
                return
            当前=事件.currentTarget
            if 当前 == None or 当前.getBoundingClientRect == None:
                return
            矩形=当前.getBoundingClientRect()
            展示(事件,矩形.left,矩形.bottom)

        合并=dict(处理器)
        if 'tabIndex' not in 合并 or 合并['tabIndex'] is None:
            合并['tabIndex']=0
        合并['上下文菜单时']=右键
        合并['键按下时']=按键
        合并['data-context-menu-trigger']=''
        return 合并
    return {'getTriggerProps':取触发属性}
