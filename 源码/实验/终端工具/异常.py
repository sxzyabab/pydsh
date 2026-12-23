'''终端工具在边界的失败。

入参不合法在抛出点用工具参数错误。没有调用方、或后台发送缺任务服务，
记 ToolContextUnavailableError。加载配置不进工具结果'''
from __future__ import annotations
from ...模型后端.llm import harness错误

class 终端配置错误(ValueError):
    'tool-terminal 的配置不合法，改配置才能过'

class 终端工具错误(harness错误):
    '终端工具没有调用方，或后台发送缺任务服务'
    def __init__(自身,消息:str):
        '码固定。名字与已经落盘的工具结果一致'
        super().__init__(消息,'TOOL_CONTEXT_UNAVAILABLE')
        自身.name='ToolContextUnavailableError'
