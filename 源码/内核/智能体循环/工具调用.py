'''一步助手工具调用的调度。

本文件不再自己实现派发池：tool/call 与 tool/result 的写入顺序、独占屏障与并行上限
全由 工具注册表_原生 的唯一调度池负责，这里只把本轮参数翻成它的输入
'''
from dataclasses import dataclass as 数据类
from ...依赖.工具 import 去掉壳
from ..工具注册表_原生 import 执行工具批次

__all__=('执行工具调用','工具调度')

@数据类(frozen=True)
class 工具调度:
    '一步工具调用调度完的结局。已收束对应批次的 concluded'
    已收束:bool

def 执行工具调用(上下文,轮次,步骤,工具调用列表,接受上下文):
    '按在线并发模式调度一步助手工具调用。调用线程阻塞到整批结束，返回工具调度'
    智能体=上下文.agents.要求发起方()
    部署上限=上下文.agentLoop.配置.最大并行工具调用#属性每次穿透读设置源
    结局=执行工具批次(
        {'calls':工具调用列表,'agent':智能体,'log':{'turn':轮次,'step':步骤}},
        去掉壳(上下文.tools),#上下文壳不转发下标，先落到原服务
        部署上限,
    )
    for 上下文块 in 结局['additionalContexts']:
        接受上下文(上下文块)
    return 工具调度(结局['concluded'])
