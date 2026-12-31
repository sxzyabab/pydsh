'已宣告 workspace/changes 的摘要缓存。读到或确认缺失后不再读'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .改动 import 改动摘要网址
lazy from .宿主读存储 import 宿主读存储,读取策略
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['改动摘要存储']


class 改动摘要存储(宿主读存储):
    '摘要、缺失或正在读'
    def __init__(自身,上下文:上下文):
        '摘要和缺失都留到连接被换掉'
        super().__init__(读取策略(
            加载态='loading',失败态='missing',可重试=False),上下文)

    def 加载(自身,会话标识:object,序号:object):
        '每个坐标读一次'
        自身.加载网址(改动摘要网址(会话标识,序号))
