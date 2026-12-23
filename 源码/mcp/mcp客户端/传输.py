'传输工厂：按插件已解析配置创建对应的 MCP 传输'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from mcp.client.stdio import StdioServerParameters,stdio_client
from mcp.client.streamable_http import streamable_http_client
from ...子进程.子进程 import 擦洗父环境
from .异常 import MCP错误

__all__=['创建传输','合并子环境','MCP错误','传输']

@数据类(frozen=True)
class 传输:
    '一次 MCP 传输。stdio 用参数，streamable-http 用网址和头'
    种类:str
    工厂:object
    参数:object=None
    网址:object=None
    请求头:object=None

def 合并子环境(额外:dict)->dict:
    '已擦洗的父进程环境，再叠加上配置里显式给出的环境项'
    环境=擦洗父环境()
    环境.update(额外)
    return 环境

def 创建传输(配置:dict)->传输:
    '从已解析的插件配置创建 MCP 传输（stdio 或 streamable-http）。配置为 dict'
    种类=配置['transport']
    if 种类=='stdio':
        工作目录=配置['cwd']
        参数=StdioServerParameters(
            command=配置['command'],
            args=list(配置['args']),
            env=合并子环境(配置['env']),
            cwd=None if 工作目录=='' else 工作目录,#空串表示不设 cwd
        )
        return 传输('stdio',stdio_client,参数)
    if 种类=='streamable-http':
        return 传输('streamable-http',streamable_http_client,网址=配置['url'],请求头=dict(配置['headers']))
    raise MCP错误(f'mcp-client：未知传输 {种类}')
