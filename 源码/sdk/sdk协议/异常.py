__all__=(#仅中文公开名
    'JSONRPC传输错误','JSONRPC响应错误','JSONRPC请求超时',
)#公开面结束

class JSONRPC传输错误(Exception):
    '本包异常基类。写出失败、输入关闭与端点自行关闭都在这里'

class JSONRPC响应错误(JSONRPC传输错误):
    '对端返回了 JSON-RPC 错误对象，保留线上 code 与可选 data'
    def __init__(自身,码,消息,数据=None):
        '记下线上错误码、消息与可选载荷'
        super().__init__(消息)
        自身.code=码#对端未给时为 None
        自身.message=消息
        自身.data=数据

class JSONRPC请求超时(JSONRPC传输错误):
    '一次请求在给定上限内没有回包。端点已撤掉未决登记，迟到的响应会被忽略'
