'''Ralph 失败。按调用方的处置分类。

配置类型错误只在加载期抛，不进工具结果。工具参数用工具参数错误。
其余种类离开执行函数时映射成 RalphError 或 ToolContextUnavailableError'''
from __future__ import annotations
from collections.abc import Callable as 可调用
from ...模型后端.llm import harness错误

__all__=[
    '错误','拉尔夫类型非法','拉尔夫提供方缺失','拉尔夫提供方不支持',
    '拉尔夫工作流失败','拉尔夫结果非法','拉尔夫轮次失败','拉尔夫需要智能体',
    '拉尔夫工具失败','收成拉尔夫失败',
]


class 错误(Exception):
    'Ralph 失败的基类'

class 拉尔夫类型非法(错误,TypeError):
    '部署配置的类型不对，改配置才能过'

class 拉尔夫提供方缺失(错误,LookupError):
    '点名的子智能体提供方没有登记'

class 拉尔夫提供方不支持(错误,NotImplementedError):
    '提供方没有结构化输出，或会继承父上下文'

class 拉尔夫工作流失败(错误,RuntimeError):
    '子智能体启动或等待失败，没有产出可信任的结果'

class 拉尔夫结果非法(错误,ValueError):
    '子智能体交回的报告或终态对不上契约，不要采用这份结果'

class 拉尔夫轮次失败(错误):
    '一轮子体在写出结构化报告之前失败。消息里带着上一份交接'

class 拉尔夫需要智能体(错误):
    '这次调用没有发起它的智能体'


_失败码表=(
    (拉尔夫提供方缺失,'RALPH_PROVIDER_UNAVAILABLE','RalphError'),
    (拉尔夫提供方不支持,'RALPH_PROVIDER_UNSUPPORTED','RalphError'),
    (拉尔夫工作流失败,'RALPH_WORKFLOW_FAILED','RalphError'),
    (拉尔夫结果非法,'RALPH_INVALID_RESULT','RalphError'),
    (拉尔夫轮次失败,'RALPH_ROUND_FAILED','RalphError'),
    (拉尔夫需要智能体,'TOOL_CONTEXT_UNAVAILABLE','ToolContextUnavailableError'),
)


class 拉尔夫工具失败(harness错误):
    'Ralph 失败在工具结果上的投影'
    def __init__(自身,消息:str,码:str,名字:str):
        '码和名字来自领域类型'
        super().__init__(消息,码)
        自身.name=名字

def 取拉尔夫失败码(错误:object)->tuple|None:
    '没登记的类型返回 None。配置用的类型错误不在表里'
    for 类型,码,名字 in _失败码表:
        if isinstance(错误,类型):
            return 码,名字
    return None

def 收成拉尔夫失败(抛出:BaseException):
    '执行函数出口。没登记的类型原样再抛。参数不叫错误，避免盖住同名基类'
    if isinstance(抛出,错误):
        登记=取拉尔夫失败码(抛出)
        if 登记 is None:
            raise 抛出
        码,名字=登记
        raise 拉尔夫工具失败(str(抛出),码,名字) from 抛出
    raise 抛出

def 包成工具失败(函数:可调用)->可调用:
    '登记工具时套上'
    def 执行(参数:object,执行上下文:object)->object:
        '跑原来的执行函数，出口收成'
        try:
            return 函数(参数,执行上下文)
        except 错误 as 抛出:
            收成拉尔夫失败(抛出)
    return 执行
