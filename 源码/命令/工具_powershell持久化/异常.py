'''持久 pwsh 的配置失败在工具结果上的投影。

description 为空是参数问题，码用 INVALID_ARGS。消息保持抛出处原文，
不用工具参数错误的英文前缀。'''
from __future__ import annotations
lazy from ...模型后端.llm import harness错误

__all__=['持久命令错误']

class 持久命令错误(harness错误):
    '持久 pwsh 配置不合法。工具结果记 ToolArgsError'
    def __init__(自身,消息:str):
        '消息由抛出处写完整'
        super().__init__(消息,'INVALID_ARGS')
        自身.name='ToolArgsError'
