'''共享 computerUse 上同时只能有一个登记名。已经有人占着时即使同名也拒绝，槽占到这次登记被拆除。
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from . import 异常,标识构造
lazy from .标识构造 import 提供方名工具
lazy from .异常 import 计算机操作错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
__all__=['计算机操作错误','计算机操作登记表','提供方名工具']

class 计算机操作登记表(服务):
    '共享计算机操作服务上的唯一提供方槽'
    def __init__(自身,上下文:上下文):
        '服务名是 computerUse'
        super().__init__(上下文,'computerUse')
        自身.登记名=None

    @property
    def 获取提供方名(自身)->str|None:
        '已登记的提供方名。拆除登记之后才变回空'
        return 自身.登记名

    def 登记(自身,名称:str)->可调用:
        '占住唯一槽，直到这次登记被拆除。已经有人占着，即使同名也拒绝'
        if 自身.登记名 is not None:
            raise 计算机操作错误(f'计算机操作提供方 "{自身.登记名}" 已经登记')
        def 写入登记()->可调用:
            '写入这个名字，拆除时只清掉它'
            自身.登记名=名称
            def 拆除登记():
                '清掉本次写入的名字'
                自身.登记名=None
            return 拆除登记
        return 自身.所属上下文.副作用(写入登记,'computerUse.register()')

default=计算机操作登记表
