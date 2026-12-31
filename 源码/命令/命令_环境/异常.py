'''命令环境贡献方失败在工具结果上的投影。

SHELL_ENV_CONTRIBUTION_INVALID 是收集阶段已经落盘的码。
贡献方交回未声明的键或非字符串时，这次命令不跑。'''
from __future__ import annotations
lazy from ...模型后端.llm import harness错误

__all__=['命令解释器环境错误']

class 命令解释器环境错误(harness错误,ValueError):
    '贡献方的名字、键或值不合法。改贡献方才能过'
    def __init__(自身,消息:str):
        '消息点名贡献方和键'
        super().__init__(消息,'SHELL_ENV_CONTRIBUTION_INVALID')
        自身.name='ShellEnvError'
