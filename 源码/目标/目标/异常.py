'''目标失败。

`目标域错误` 把目标失败和别处失败分开。
`目标折叠错误` 是持久变更解不出来，这次读到的折叠不可信，同时是 RuntimeError。
`目标错误` 是工具结果边界上的载体：name 与 code 进会话日志。
领域内不按码分支，命令只 except 这一类。'''
from __future__ import annotations
lazy from ...模型后端.llm import harness错误

__all__=['目标域错误','目标折叠错误','目标错误']

class 目标域错误(Exception):
    '目标域失败的基类'

class 目标折叠错误(目标域错误,RuntimeError):
    '持久目标变更解码或回放失败。这次读到的状态不可信'

class 目标错误(目标域错误,harness错误):
    '目标失败在工具结果里的投影。码是工具结果的身份，领域内不按它分支'
    def __init__(自身,消息:str,码:str):
        harness错误.__init__(自身,消息,码)
        自身.name='GoalError'
