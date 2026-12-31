'''网页工具在边界的失败。

领域失败没有码。离开执行函数时从类型映射成 WebError。
查询和 URL 不合法记 ToolArgsError。加载配置不进工具结果'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from ...模型后端.llm import harness错误
lazy from ..web import 网络错误,取失败码

__all__=['网页工具错误','网页工具失败','收成网页失败','包成工具失败']


class 网页工具错误(ValueError):
    '查询、URL 或工具配置不合法，改了就能过'

class 网页工具失败(harness错误):
    '网页失败在工具结果上的投影，保留 name 与 code'
    def __init__(自身,消息:str,码:str,名字:str):
        '码和名字来自领域类型，或本层判定这是参数错误'
        super().__init__(消息,码)
        自身.name=名字

def 收成网页失败(错误:object):
    '执行函数出口'
    if isinstance(错误,网页工具错误):
        raise 网页工具失败(str(错误),'INVALID_ARGS','ToolArgsError') from 错误
    if isinstance(错误,网络错误):
        raise 网页工具失败(str(错误),取失败码(错误),'WebError') from 错误
    raise 错误

def 包成工具失败(函数:可调用)->可调用:
    '登记工具时套上'
    def 执行(参数:dict,执行上下文:object)->object:
        '跑原来的执行函数，出口收成'
        try:
            return 函数(参数,执行上下文)
        except (网页工具错误,网络错误) as 错误:
            收成网页失败(错误)
    return 执行
