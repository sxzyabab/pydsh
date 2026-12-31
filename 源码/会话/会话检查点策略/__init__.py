'语义耐久检查点：在模型流、顶层工具与步骤前把活会话落盘，再把下游结果原样交回去。检查点只指这一次落盘'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy from . import 异常
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行

包名='@deepseek-ai/dsh-session-checkpoint-policy'

__all__=['会话检查点策略插件','检查点策略错误']

class 会话检查点策略插件:
    '在模型流、顶层工具与步骤前把活会话落盘'
    依赖=['llm','sessionPersistence','sessions','tools']

    def __init__(自身,上下文:上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        上下文=自身.上下文
        def 处理模型流(派发对象:object,选项:dict,下一步:可调用)->object:
            '有会话时，迭代开始前先落盘'
            会话标识=选项['sessionId'] if 'sessionId' in 选项 else None
            if 会话标识 is None:
                return 下一步()
            会话=上下文.sessions.获取(会话标识)
            if 会话 is None:
                return 下一步()
            def 生成检查点后流():
                '先落盘，再让出下游块'
                上下文.sessions.落盘(会话)
                yield from 下一步()
            return 生成检查点后流()
        上下文.监听('llm/stream',处理模型流)
        def 处理工具执行(派发对象:object,执行上下文:工具执行,下一步:可调用)->object:
            '顶层派发前落盘'
            if 执行上下文.智能体 is None or 执行上下文.父令牌 is not None:
                return 下一步()
            上下文.sessions.落盘(执行上下文.智能体.session)
            return 下一步()
        上下文.监听('tools/execute',处理工具执行)
        def 处理步骤前(派发对象:object,载荷:dict,下一步:可调用)->object:
            '每步请求前先把上一步提交落盘'
            上下文.sessions.落盘(载荷['agent'].session)
            return 下一步()
        上下文.监听('agent/pre-step',处理步骤前)

default=会话检查点策略插件
