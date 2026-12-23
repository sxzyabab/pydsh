'''子进程缝的失败。错误码沿用上游 code，给调用方按码分支'''
from __future__ import annotations

__all__=['子进程错误','可执行未找到错误']


class 子进程错误(Exception):
    '子进程查找、启动或运行失败'
    def __init__(自身,消息:str,错误码:str,原因:object=None):
        '错误码是上游 code 原文'
        super().__init__(消息)
        自身.code=错误码
        自身.name='SubprocessError'
        if 原因 is not None:
            自身.__cause__=原因


class 可执行未找到错误(子进程错误):
    '可执行查找完成但没有找到可执行文件'
    def __init__(自身,消息:str,原因:object=None):
        '记下提供方查找诊断与可选原始失败'
        super().__init__(消息,'SUBPROCESS_EXECUTABLE_NOT_FOUND',原因)
        自身.name='SubprocessExecutableNotFoundError'
