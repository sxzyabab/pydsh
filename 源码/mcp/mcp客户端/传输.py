'传输工厂：按插件已解析配置创建对应的 MCP 传输'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from mcp.client.stdio import StdioServerParameters,stdio_client
lazy from mcp.client.streamable_http import streamable_http_client
lazy from ...子进程.子进程 import 父环境工具
lazy from .异常 import MCP错误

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
    环境=父环境工具.擦洗父环境()
    环境.update(额外)
    return 环境

def 创建传输(配置)->传输:
    '从已解析的插件配置创建 MCP 传输（stdio 或 streamable-http）'
    if 配置.传输=='stdio':
        参数=StdioServerParameters(
            command=配置.命令,
            args=list(配置.参数),
            env=合并子环境(配置.环境),
            cwd=None if 配置.工作目录=='' else 配置.工作目录,#空串表示不设 cwd
        )
        return 传输('stdio',stdio_client,参数)
    if 配置.传输=='streamable-http':
        return 传输('streamable-http',streamable_http_client,网址=配置.网址,请求头=dict(配置.请求头))
    raise MCP错误(f'mcp-client：未知传输 {配置.传输}')
