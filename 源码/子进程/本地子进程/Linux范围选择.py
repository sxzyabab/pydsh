'Linux 原生包含的选择器。探测只在首次或上次结论失效后再跑'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类

@数据类(frozen=True)
class Linux范围决定:
    '一次包含决定'
    种类:str
    原因:str
    代数:int=0

class Linux范围选择器:
    '提供方寿命内的 Linux scope 选择。选择是同步的'
    def __init__(自身,探测:可调用,确认管理器:可调用):
        '探测交回是否可用；确认管理器交回用户管理器是否仍可达'
        自身.探测=探测
        自身.确认管理器=确认管理器
        自身.状态='unprobed'
        自身.代数=0

    def 选择(自身)->Linux范围决定:
        '为一次合格启动选择包含方式'
        if 自身.状态=='unprobed':
            return 自身._探测()
        if 自身.状态=='available':
            if 自身.确认管理器():
                return Linux范围决定('scope','manager-confirmed',自身.代数)
            return Linux范围决定('fallback','manager-unconfirmed',自身.代数)
        return 自身._探测()

    def 范围未启动(自身,代数:int):
        '该代启动没能拉起目标时，下次重新探测'
        if 代数==自身.代数:
            自身.状态='unprobed'

    def _探测(自身)->Linux范围决定:
        '跑一次深探测并记下结论'
        自身.代数+=1
        if 自身.探测():
            自身.状态='available'
            return Linux范围决定('scope','probe-available',自身.代数)
        自身.状态='unavailable'
        return Linux范围决定('fallback','probe-unavailable',自身.代数)
