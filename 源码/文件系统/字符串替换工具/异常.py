'''字符串替换工具的参数或命令不合法。文件状态仍用文件系统类型。

离开执行函数时，本类记 ToolArgsError，文件系统失败记 FsError'''
from __future__ import annotations
lazy from ...模型后端.llm import harness错误
lazy from ..文件系统 import 文件系统错误,失败码表

class 错误(ValueError):
    '参数或命令不合法，改调用就能过'

class 字符串替换失败(harness错误):
    '字符串替换失败在工具结果上的投影，保留 name 与 code'
    def __init__(自身,消息:str,码:str,名字:str):
        '码和名字来自领域类型'
        super().__init__(消息,码)
        自身.name=名字

def 收成字符串替换失败(失败:Exception):
    '执行函数出口'
    if isinstance(失败,文件系统错误):
        raise 字符串替换失败(str(失败),失败码表.取失败码(失败),'FsError') from 失败
    if isinstance(失败,错误):
        raise 字符串替换失败(str(失败),'INVALID_ARGS','ToolArgsError') from 失败
    raise 失败
