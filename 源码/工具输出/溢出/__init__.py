'溢出后端。保存全文，返回定位器和检索提示。每个上下文只能有一个'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from . import 类型
lazy from .类型 import 溢出来源,保存请求,溢出引用
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['溢出插件','溢出来源','保存请求','溢出引用']

class 溢出插件(服务):
    '溢出后端。保存全文，返回定位器和检索提示。每个上下文只能有一个'
    def __init__(自身,上下文:上下文):
        '注册为 spillStore'
        super().__init__(上下文,'spillStore')

    def 保存文本(自身,请求:保存请求)->溢出引用:
        '持久 请求.内容。失败时抛出，由调用方决定是否保留内联结果'
        raise NotImplementedError('SpillStore.saveText')

default=溢出插件
