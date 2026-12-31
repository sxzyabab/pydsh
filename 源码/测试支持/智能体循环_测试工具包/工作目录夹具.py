'结构桩用的工作目录。不检查磁盘，也不写会话'
from __future__ import annotations
lazy import os
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话

__all__=['目录桩']

class 目录桩:
    '头里有 cwd 就用它，否则用构造时的回退目录'
    def __init__(自身,回退:str):
        '记下回退目录'
        自身.默认目录=回退
        自身.defaultDirectory=回退

    def 取当前目录(自身,会话:会话)->str:
        '头里有 cwd 就用它，否则用回退'
        目录=会话.header.get('cwd')
        if 目录 is None:
            return 自身.默认目录
        return 目录

    def 确保目录(自身,智能体:object)->str:
        '不创建目录，直接返回当前目录'
        return 自身.取当前目录(智能体.session)

    def 切换目录(自身,智能体:object,路径:str)->str:
        '桩不改目录，直接交回传入路径'
        return 路径

    @classmethod
    def 挂上(类,上下文:上下文,默认目录:str|None=None):
        '把目录桩登记成 workingDirectory'
        if 默认目录 is None:
            默认目录=os.getcwd()
        上下文.提供服务('workingDirectory',类(默认目录))
