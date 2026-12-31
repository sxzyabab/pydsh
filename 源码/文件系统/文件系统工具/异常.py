'''文件系统工具在边界的失败。

领域失败没有码。工具结果要记 name 与 code，只在离开执行函数时从类型映射产生。
参数和组合不合法走 ToolArgsError，文件状态走 FsError'''
from __future__ import annotations
lazy from ...模型后端.llm import harness错误
lazy from ..文件系统 import 文件系统错误,失败码表,尚未观察,版本过期

__all__=['工具文件系统错误','文件系统工具失败','失败收成工具']

class 工具文件系统错误(ValueError):
    '文件系统工具的参数或组合不合法，改参数或组合就能过'

class 文件系统工具失败(harness错误):
    '文件系统工具失败在工具结果上的投影，保留 name 与 code'
    def __init__(自身,消息:str,码:str,名字:str):
        '码和名字来自领域类型，或本层判定这是参数错误'
        super().__init__(消息,码)
        自身.name=名字

class 失败收成工具:
    '执行函数出口的两次转换：领域失败换成框架错误，可补救的失败换成更明确的提示'

    @staticmethod
    def 收成工具失败(错误:Exception):
        '执行函数出口：领域失败换成工具结果能记下的框架错误'
        if isinstance(错误,工具文件系统错误):
            raise 文件系统工具失败(str(错误),'INVALID_ARGS','ToolArgsError') from 错误
        if isinstance(错误,文件系统错误):
            raise 文件系统工具失败(str(错误),失败码表.取失败码(错误),'FsError') from 错误
        raise 错误

    @staticmethod
    def 补救文件系统错误(错误:Exception,展示路径:str)->Exception:
        '尚未观察换成先读再试；版本过期保留原因并要求重读。类型不变'
        if isinstance(错误,尚未观察):
            补救=尚未观察(f'不能修改「{展示路径}」：尚未读取该文件，请先读取再重试')
            补救.__cause__=错误
            return 补救
        if isinstance(错误,版本过期):
            补救=版本过期(f'{错误}。请重新读取该文件后再试')
            补救.__cause__=错误
            return 补救
        return 错误
