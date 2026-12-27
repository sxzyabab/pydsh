'面向模型的 web_search 与 web_fetch 工具'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from pydantic import BaseModel,ConfigDict,Field
from . import 异常,搜索,抓取
from .异常 import 网页工具错误

from .搜索 import (
    网络搜索最大结果数,
    应用网络搜索工具,
    格式化搜索输出,
    解析搜索参数,
    呈现搜索调用,
    呈现搜索结果,
    搜索元自值,
    搜索元自结果,
)
from .抓取 import (
    应用网络抓取工具,
    格式化抓取输出,
    解析抓取参数,
    呈现抓取调用,
    呈现抓取结果,
    抓取元自值,
    抓取元自结果,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '包名','tool_web插件','网络工具配置',
    '网页工具错误',
    '网络搜索最大结果数','应用网络搜索工具','格式化搜索输出',
    '解析搜索参数','呈现搜索调用','呈现搜索结果','搜索元自值','搜索元自结果',
    '应用网络抓取工具','格式化抓取输出','解析抓取参数',
    '呈现抓取调用','呈现抓取结果','抓取元自值','抓取元自结果',
]

包名='@deepseek-ai/dsh-tool-web'
默认网络工具超时毫秒=30000#协作式工具调用超时预算（毫秒）
默认抓取最大输出字符=200000#一次 web_fetch 输出及同步转换源字符上限

class 网络工具配置(BaseModel):
    '两个 web 工具的开关与限额。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    搜索开关:bool=Field(True,alias='search',description='是否注册 web_search')
    抓取开关:bool=Field(True,alias='fetch',description='是否注册 web_fetch')
    搜索结果上限:int=Field(网络搜索最大结果数,alias='searchMaxResults',gt=0,description='一次 web_search 返回的来源上限')
    抓取超时毫秒:int=Field(默认网络工具超时毫秒,alias='fetchTimeoutMs',gt=0,description='web_fetch 协作超时预算')
    搜索超时毫秒:int=Field(默认网络工具超时毫秒,alias='searchTimeoutMs',gt=0,description='web_search 协作超时预算')
    抓取输出字符上限:int=Field(默认抓取最大输出字符,alias='fetchMaxOutputChars',gt=0,description='一次 web_fetch 的输出字符上限')


class tool_web插件:
    """注册已启用的 web 工具。
    协作超时预算写入 ToolDefinition.timeoutMs，由超时策略强制执行"""
    依赖=['tools','web','systemPrompt']
    Config=网络工具配置

    def __init__(自身,上下文:上下文,配置值:网络工具配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置=自身.配置值
        if 配置.搜索开关 is True:#布尔配置，不是判空
            应用网络搜索工具(上下文,配置.搜索结果上限,配置.搜索超时毫秒,配置.抓取开关)
        if 配置.抓取开关 is True:
            应用网络抓取工具(上下文,配置.抓取超时毫秒,配置.抓取输出字符上限)

default=tool_web插件

