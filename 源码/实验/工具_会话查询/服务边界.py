'''模型安全的会话检索调用与错误翻译边界。

码只在这里出现：工具结果按 name 与 code 落盘。领域异常没有码，
这一层按类型映射成原来的码和给模型看的文案。'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...模型后端.llm import harness错误,异常工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
lazy from ...会话检索.会话查询 import (
    会话查询错误,会话查询已中止,会话已损坏,会话事件不存在,会话查询索引失败,
    会话查询游标非法,会话查询过滤非法,会话查询上限非法,会话查询文本非法,
    会话谱系非法,会话表面非法,会话查询窗口非法,会话持久化失败,会话搜索未启用,
    会话不存在,会话查询游标过期,
)

__all__=['工具会话查询错误','会话查询工具未授权','查询服务边界工具']

不可打印服务错误='[unprintable session query failure]'#无法打印的失败占位

#一个领域类型对应一个已经落过盘的码。顺序无关，表里不放父类
_失败码表=(
    (会话查询已中止,'SESSION_QUERY_ABORTED','session query was cancelled'),
    (会话已损坏,'SESSION_QUERY_CORRUPT_SESSION','session event history is corrupt'),
    (会话事件不存在,'SESSION_QUERY_EVENT_NOT_FOUND','session event was not found'),
    (会话查询索引失败,'SESSION_QUERY_INDEX_FAILED','session search index is unavailable'),
    (会话查询游标非法,'SESSION_QUERY_INVALID_CURSOR','session search continuation is invalid'),
    (会话查询过滤非法,'SESSION_QUERY_INVALID_FILTER','session query filters were rejected'),
    (会话查询上限非法,'SESSION_QUERY_INVALID_LIMIT','session query result limit was rejected'),
    (会话查询文本非法,'SESSION_QUERY_INVALID_QUERY','session query was rejected'),
    (会话谱系非法,'SESSION_QUERY_INVALID_LINEAGE','session lineage is invalid'),
    (会话表面非法,'SESSION_QUERY_INVALID_SURFACE','session event history is invalid'),
    (会话查询窗口非法,'SESSION_QUERY_INVALID_WINDOW','session event window is invalid'),
    (会话持久化失败,'SESSION_QUERY_PERSISTENCE_FAILED','session history storage is unavailable'),
    (会话搜索未启用,'SESSION_QUERY_SEARCH_DISABLED','session search is disabled in this deployment'),
    (会话不存在,'SESSION_QUERY_SESSION_NOT_FOUND','session was not found'),
    (会话查询游标过期,'SESSION_QUERY_STALE_CURSOR','session history changed while paging; retry the complete search call'),
)


class 工具会话查询错误(harness错误):
    '检索失败在工具边界的投影。name 保持 HarnessError，与已经落盘的工具结果一致'
    def __init__(自身,消息:str,码:str):
        '码来自领域类型映射，或本层自己的工具失败'
        super().__init__(消息,码)
        自身.name='HarnessError'


class 会话查询工具未授权(工具会话查询错误):
    '目标不在调用方工作区里'
    def __init__(自身,消息:str='session target is outside the caller workspace'):
        '码固定为 SESSION_QUERY_TOOL_UNAUTHORIZED'
        super().__init__(消息,'SESSION_QUERY_TOOL_UNAUTHORIZED')


class 查询服务边界工具:
    '会话查询工具的服务调用与错误消毒'
    @staticmethod
    def 投影会话查询失败(错误:object)->工具会话查询错误|None:
        '登记过的类型换成模型安全文案。没登记的返回 None，由调用方收成通用失败'
        for 类型,码,文案 in _失败码表:
            if isinstance(错误,类型):
                return 工具会话查询错误(文案,码)
        return None

    @staticmethod
    def 未授权目标()->会话查询工具未授权:
        '工作区外目标的稳定未授权错误'
        return 会话查询工具未授权()

    @staticmethod
    def 通用失败()->工具会话查询错误:
        '通用工具失败'
        return 工具会话查询错误('session query operation failed','SESSION_QUERY_TOOL_FAILED')

    @staticmethod
    def 调用(上下文:上下文,信号:object,操作名:str,执行:可调用)->object:
        '内含一次服务调用并消毒错误'
        try:
            return 执行()
        except Exception as 错误:
            raise 查询服务边界工具.消毒错误(上下文,操作名,错误)

    @staticmethod
    def 消毒错误(上下文:上下文,操作名:str,错误:object)->工具会话查询错误:
        '把任意失败收成模型安全的工具错误'
        上下文.日志.警告('tool-session-query: '+操作名+' failed: '+查询服务边界工具.完整错误(错误))#宿主日志留全量诊断
        if isinstance(错误,会话查询错误):
            投影=查询服务边界工具.投影会话查询失败(错误)
            if 投影 is not None:
                return 投影
        if isinstance(错误,会话查询工具未授权):
            return 查询服务边界工具.未授权目标()
        return 查询服务边界工具.通用失败()

    @staticmethod
    def 完整错误(错误:object)->str:
        '渲染错误及 cause 链'
        return 异常工具.错误链(错误)
