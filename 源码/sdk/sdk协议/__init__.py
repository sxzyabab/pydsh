'''换行分隔 JSON-RPC 2.0 的线协议：帧切分、消息构造与分类、客户端侧端点、方法载荷字段名。

本包不依赖 cordis，也不登记任何服务：它只描述两个进程之间说什么话，谁说、怎么接由上层定。
'''
from __future__ import annotations
lazy from . import (
    类型,
    消息,
    帧,
    异常,
    传输,
)
lazy from .异常 import 远程调用传输错误,远程调用响应错误,远程调用请求超时
lazy from .传输 import 换行JSONRPC传输
lazy from .帧 import 换行帧解码器,ndjson帧工具#帧面。ACP 与 SDK 共用同一套切行规则
lazy from .消息 import jsonrpc消息工具#消息面。组包与分类对调用方可见

__all__=[
    '远程调用传输错误','远程调用响应错误','远程调用请求超时',
    '换行JSONRPC传输',
    '换行帧解码器','ndjson帧工具',
    'jsonrpc消息工具',
]
