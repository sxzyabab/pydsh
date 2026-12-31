'把一条服务器条目挂成 mcp 客户端实例。连接逻辑全在 mcp 客户端，这里只转配置'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..mcp客户端 import 连接工具
lazy from .条目 import 转客户端配置
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .条目 import 服务器条目

__all__=['挂载实例']


def 挂载实例(上下文:上下文,名:str,条目:服务器条目)->object:
    '按条目起一条 mcp 客户端连接，返回 ready 与 dispose'
    配置=转客户端配置(名,条目)
    策略=连接工具.解析重连策略(配置.重连.model_dump(by_alias=True),f'mcp-manager（{名}）：reconnect')
    return 连接工具.启动连接(上下文,配置,策略)
