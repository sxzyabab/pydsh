'''换行分隔 JSON-RPC 2.0 的线协议：帧切分、消息构造与分类、客户端侧端点、方法载荷字段名。

本包不依赖 cordis，也不登记任何服务：它只描述两个进程之间说什么话，谁说、怎么接由上层定。
'''
from . import (
    类型,
    消息,
    帧,
    异常,
    传输,
)
from .异常 import JSONRPC传输错误,JSONRPC响应错误,JSONRPC请求超时#异常面
from .传输 import 换行JSONRPC传输,归一对象参数#端点面
from .帧 import 换行帧解码器,编码ndjson行#帧面。ACP 与 SDK 共用同一套切行规则
from .消息 import (
    构造jsonrpc请求,构造jsonrpc通知,构造jsonrpc成功响应,构造jsonrpc错误响应,
    分类jsonrpc消息,
)#消息面。组包与分类对调用方可见

__all__=[
    '类型','消息','帧','异常','传输',
    'JSONRPC传输错误','JSONRPC响应错误','JSONRPC请求超时',
    '换行JSONRPC传输','归一对象参数',
    '换行帧解码器','编码ndjson行',
    '构造jsonrpc请求','构造jsonrpc通知','构造jsonrpc成功响应','构造jsonrpc错误响应',
    '分类jsonrpc消息',
]
