from __future__ import annotations

class mcp资源错误(Exception):
    'MCP 资源登记或派发失败'
    def __init__(自身,消息:str):
        '用原样英文消息构造'
        super().__init__(消息)
