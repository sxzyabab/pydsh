'把 mcp 管理器的授权结束阶段映射成插件页结果词'
from __future__ import annotations

__all__=['映射阶段']


def 映射阶段(阶段:str)->str:
    '授权结束阶段映射成插件页的结果词'
    if 阶段=='authorized':
        return 'succeeded'
    if 阶段=='cancelled':
        return 'cancelled'
    return 'failed'
