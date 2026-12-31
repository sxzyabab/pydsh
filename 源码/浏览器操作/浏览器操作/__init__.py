'''共享 browserUse 上同时只能有一个登记名。重复登记即使同名也失败，槽占到调用方纤程拆除。
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import 异常
lazy from ...依赖.cordis import 服务
lazy from .异常 import 浏览器操作错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['浏览器操作错误','浏览器操作登记表']

class 浏览器操作登记表(服务):
    '共享浏览器操作服务上的唯一提供方槽'
    def __init__(自身,上下文:上下文):
        '登记为 browserUse'
        super().__init__(上下文,'browserUse')
        自身.登记名=None

    @property
    def 提供方名(自身)->str|None:
        '当前登记名。拆除完成前仍可读'
        return 自身.登记名

    def 登记(自身,名称:str)->object:
        '占用唯一提供方槽直到拆除。重复登记即使同名也失败'
        if 自身.登记名 is not None:
            raise 浏览器操作错误(f'浏览器操作提供方 "{自身.登记名}" 已经登记')
        def 写入登记()->可调用:
            '写入本登记并在拆除时清空'
            自身.登记名=名称
            def 拆除登记():
                '只清掉本次写入的名'
                自身.登记名=None
            return 拆除登记
        return 自身.所属上下文.副作用(写入登记,'browserUse.register()')

default=浏览器操作登记表
