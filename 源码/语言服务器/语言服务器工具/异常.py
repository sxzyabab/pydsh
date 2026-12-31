'语言服务器工具在工具结果上的失败'
from __future__ import annotations
lazy from ...模型后端.llm import harness错误

__all__=['语言服务器工具错误','语言服务器工具失败']


class 语言服务器工具错误(Exception):
    '本包失败的基类'


class 语言服务器工具失败(语言服务器工具错误,harness错误):
    '语言服务器失败在工具结果上的投影。name 保持 LspError'
    def __init__(自身,消息:str,码:str):
        '码来自领域类型'
        harness错误.__init__(自身,消息,码)
        自身.name='LspError'
