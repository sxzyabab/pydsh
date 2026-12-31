'''本地 PowerShell 执行失败在工具结果上的投影。

配置数值和提供方交回的非异常失败都走这个类。原先没有线上码，
工具结果因此缺 info。LOCAL_EXEC_FAILED 只在这里产生。'''
from __future__ import annotations
lazy from ...模型后端.llm import harness错误

__all__=['本地执行错误']

class 本地执行错误(harness错误):
    '本地 PowerShell 的配置或执行失败。工具结果记 LocalExecError'
    def __init__(自身,消息:str):
        '消息由抛出处写完整'
        super().__init__(消息,'LOCAL_EXEC_FAILED')
        自身.name='LocalExecError'
