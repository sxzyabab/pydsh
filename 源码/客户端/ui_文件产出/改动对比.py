'所列改动文件的对比缓存。失败的下一次会再读'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .改动 import 改动对比网址
lazy from .宿主读存储 import 宿主读存储,读取策略
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['改动对比存储']


class 改动对比存储(宿主读存储):
    '对比、缺失、失败或正在读'
    def __init__(自身,上下文:上下文):
        '失败态叫 error，重读只针对它'
        super().__init__(读取策略(
            加载态='loading',失败态='error',可重试=True),上下文)

    def 加载(自身,会话标识:object,序号:object,下标:object):
        '读一份对比。已有的对比和缺失保持，失败再读'
        自身.加载网址(改动对比网址(会话标识,序号,下标))
