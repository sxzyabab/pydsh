'''呈现工具在边界的失败。

参数和会话状态不合法进入工具结果时记 ToolArgsError。
文件不存在仍是文件系统类型，离开执行函数时记 FsError 与 FS_NOT_FOUND'''
from __future__ import annotations
lazy from ...模型后端.llm import harness错误
lazy from ...文件系统.文件系统 import 文件系统错误,失败码表

__all__=['呈现错误','呈现工具失败','收成呈现失败']

class 呈现错误(ValueError):
    '呈现工具的参数或会话状态不合法，改调用就能过'

class 呈现工具失败(harness错误):
    '呈现失败在工具结果上的投影，保留 name 与 code'
    def __init__(自身,消息:str,码:str,名字:str):
        '码和名字来自领域类型'
        super().__init__(消息,码)
        自身.name=名字

def 收成呈现失败(错误:Exception):
    '执行函数出口'
    if isinstance(错误,文件系统错误):
        raise 呈现工具失败(str(错误),失败码表.取失败码(错误),'FsError') from 错误
    if isinstance(错误,呈现错误):
        raise 呈现工具失败(str(错误),'INVALID_ARGS','ToolArgsError') from 错误
    raise 错误
