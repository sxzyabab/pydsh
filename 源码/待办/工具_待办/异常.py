'''待办工具在工具结果边界的失败。

name 与 code 进会话日志。配置、条目和缺少所属智能体都是同一种处置：
这次调用变成错误结果，模型读消息。进程内不按码分支。'''
from __future__ import annotations
lazy from ...模型后端.llm import harness错误

__all__=['待办错误']

class 待办错误(harness错误):
    '待办工具拒绝这次调用'
    def __init__(自身,消息:str,码:str='INVALID_ARGS'):
        super().__init__(消息,码)
        自身.name='TodoError'
