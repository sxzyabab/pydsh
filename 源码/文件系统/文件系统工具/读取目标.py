'面向模型的读工具共享的路径解析与普通文件校验'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ..文件系统 import 路径不存在,不是普通文件,缺失观察载荷
lazy from .会话工作目录 import 会话目录工具
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行

@数据类(frozen=True)
class 普通读取目标:
    '一次解析得到的目标与状态'
    目标:object
    信息:object

class 读取目标解析器:
    '把请求路径解析成普通文件目标'

    @staticmethod
    def 解析普通读取目标(上下文:上下文,执行:工具执行,请求路径:str)->普通读取目标:
        '解析路径并要求是普通文件。不存在时先记下缺失观察再抛路径不存在'
        目标=上下文.fs.解析(请求路径,会话目录工具.会话解析选项(上下文,执行))
        信息=上下文.fs.状态(目标)
        if 信息 is None:
            上下文.广播('fs/observed',目标,缺失观察载荷(),执行)
            raise 路径不存在(f'不能读取「{目标.展示路径}」：文件不存在')
        if 信息.类型!='file':
            raise 不是普通文件(f'不能读取「{目标.展示路径}」：不是普通文件')
        return 普通读取目标(目标,信息)
