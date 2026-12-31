'''session_send_message 的失败。

三种投递拒绝处置不同，所以分三个类。它们同时是工具结果边界：
name 与 code 要进会话日志，码由类型写死，调用方不传码'''
from __future__ import annotations
lazy from ...模型后端.llm import harness错误 as 框架错误

__all__=['会话消息错误','会话消息发给自己','会话已归档','会话由子智能体持有','工具上下文不可用错误']

class 会话消息错误(框架错误):
    '目标收件箱尚未接受消息前的拒绝。重试不会重复已接受的投递'
    def __init__(自身,消息:str,码:str,选项:dict|None=None):
        '码由子类按处置写死'
        super().__init__(消息,码,选项)
        自身.name='SessionMessageError'

class 会话消息发给自己(会话消息错误,ValueError):
    '目标就是调用方自己。改成另一个会话才能发'
    def __init__(自身,消息:str):
        '线上码固定'
        super().__init__(消息,'SESSION_MESSAGE_SELF')

class 会话已归档(会话消息错误):
    '目标已归档。先取消归档再发'
    def __init__(自身,消息:str):
        '线上码固定'
        super().__init__(消息,'SESSION_MESSAGE_ARCHIVED')

class 会话由子智能体持有(会话消息错误):
    '目标对这个工具不可用。不要改用同一次投递重试'
    def __init__(自身,消息:str,原因:object=None):
        '线上码固定。原因是会话控制器交回的占用'
        选项={'cause':原因} if 原因 is not None else None
        super().__init__(消息,'SESSION_MESSAGE_SUBAGENT_OWNED',选项)

class 工具上下文不可用错误(框架错误,RuntimeError):
    '工具执行缺少必需的调用方上下文。线上码固定，供工具结果落盘'
    def __init__(自身,消息:str):
        '码固定为 TOOL_CONTEXT_UNAVAILABLE'
        框架错误.__init__(自身,消息,'TOOL_CONTEXT_UNAVAILABLE')
        自身.name='ToolContextUnavailableError'
