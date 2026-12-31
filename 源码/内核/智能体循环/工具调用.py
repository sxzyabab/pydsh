'''一步助手工具调用的调度。

本文件不再自己实现派发池：tool/call 与 tool/result 的写入顺序、独占屏障与并行上限
全由 工具注册表_原生 的唯一调度池负责，这里只把本轮参数翻成它的输入
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.工具 import 去掉壳
lazy from ..工具注册表_原生 import 批次执行工具
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=('工具调度','工具调用调度器')

@数据类(frozen=True)
class 工具调度:
    '一步工具调用调度完的结局。已收束对应批次的 concluded'
    已收束:bool

class 工具调用调度器:
    '把一步助手工具调用交给唯一派发池并交回调度结局'

    @staticmethod
    def 执行(上下文:上下文,轮次:int,步骤:int,工具调用列表:list,接受上下文:可调用)->工具调度:
        '按在线并发模式调度一步助手工具调用。调用线程阻塞到整批结束，返回工具调度'
        智能体=上下文.agents.要求发起方()
        部署上限=上下文.agentLoop.配置.最大并行工具调用#属性每次穿透读设置源
        结局=批次执行工具.执行({'calls':工具调用列表,'agent':智能体,'log':{'turn':轮次,'step':步骤}},去掉壳(上下文.tools),部署上限)
        for 上下文块 in 结局['additionalContexts']:
            接受上下文(上下文块)
        return 工具调度(结局['concluded'])
