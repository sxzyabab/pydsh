from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated
lazy from ...内核.工具 import 线上键
lazy from .渲染 import 渲染资源结果
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['登记资源工具']


def 声明渲染()->可调用:
    '以归属文本渲染规范结果'
    def 渲染(server:str,结果值:object)->list:
        '把规范结果投成文本块'
        return 渲染资源结果(server,结果值)
    return 渲染


def 登记资源工具(上下文:上下文,请求:可调用)->object:
    '在消费方工具作用域登记资源操作'
    渲染=声明渲染()

    def 执行列表(server:str,cursor:str|None,执行:object)->object:
        '列出资源'
        请求体={'method':'resources/list'}
        if cursor is not None:
            请求体['cursor']=cursor
        return 请求(server,请求体,执行)

    @上下文.tools.登记(
        名称='list_mcp_resources',
        描述='列出 MCP 服务器上可用的资源。',
        渲染=渲染,
    )
    def 列资源(
        服务器:Annotated[str,线上键('server'),'已配置的 MCP 服务器名。'],
        游标:Annotated[str|None,线上键('cursor'),'此服务器返回的续页游标。']=None,
        *,
        执行,
    )->object:
        '列出资源'
        return 执行列表(服务器,游标,执行)

    def 执行模板(服务器:str,游标:str|None,执行:object)->object:
        '列出 URI 模板'
        请求体={'method':'resources/templates/list'}
        if 游标 is not None:
            请求体['cursor']=游标
        return 请求(服务器,请求体,执行)

    @上下文.tools.登记(
        名称='list_mcp_resource_templates',
        描述='列出 MCP 服务器上的参数化资源 URI 模板。',
        渲染=渲染,
    )
    def 列模板(
        服务器:Annotated[str,线上键('server'),'已配置的 MCP 服务器名。'],
        游标:Annotated[str|None,线上键('cursor'),'此服务器返回的续页游标。']=None,
        *,
        执行,
    )->object:
        '列出 URI 模板'
        return 执行模板(服务器,游标,执行)

    def 执行读取(服务器:str,资源地址:str,执行:object)->object:
        '按 URI 读取资源'
        return 请求(服务器,{'method':'resources/read','uri':资源地址},执行)

    @上下文.tools.登记(
        名称='read_mcp_resource',
        描述='按 URI 从指定服务器读取 MCP 资源。使用已列出的 URI，或展开后的资源模板。',
        渲染=渲染,
    )
    def 读资源(
        服务器:Annotated[str,线上键('server'),'已配置的 MCP 服务器名。'],
        资源地址:Annotated[str,线上键('uri'),'要读取的资源 URI。'],
        *,
        执行,
    )->object:
        '按 URI 读取资源'
        return 执行读取(服务器,资源地址,执行)

    yield 列资源
    yield 列模板
    yield 读资源
