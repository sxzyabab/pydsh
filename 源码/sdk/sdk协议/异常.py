from __future__ import annotations
__all__=(
    '远程调用传输错误','远程调用响应错误','远程调用请求超时',
)

class 远程调用传输错误(Exception):
    '本包异常基类。写出失败、输入关闭与端点自行关闭都在这里'

class 远程调用响应错误(远程调用传输错误):
    '对端返回了 JSON-RPC 错误对象，保留线上 code 与可选 data'
    def __init__(自身,码:object,消息:str,数据:object=None):
        '码与 data 是线路字段，消息给人看'
        super().__init__(消息)
        自身.code=码
        自身.message=消息
        自身.data=数据

class 远程调用请求超时(远程调用传输错误):
    '一次请求在给定上限内没有回包。端点已撤掉未决登记，迟到的响应会被忽略'
