'面向模型的读工具共享的路径解析与普通文件校验'
from dataclasses import dataclass as 数据类
from ..文件系统 import 路径不存在,不是普通文件
from .会话工作目录 import 会话解析选项

@数据类(frozen=True)
class 普通读取目标:
    '一次解析得到的目标与 stat。目标与信息仍是文件系统 dict'
    目标:object
    信息:object

def 解析普通读取目标(上下文,执行,请求路径):
    '解析路径并要求是普通文件。不存在时先记下缺失观察再抛 FS_NOT_FOUND。'
    目标=上下文.fs.解析(请求路径,会话解析选项(上下文,执行))
    信息=上下文.fs.状态(目标)
    if 信息 is None:
        上下文.广播('fs/observed',目标,{'kind':'absent'},执行)
        raise 路径不存在(f'不能读取「{目标["displayPath"]}」：文件不存在')
    if 信息['type']!='file':
        raise 不是普通文件(f'不能读取「{目标["displayPath"]}」：不是普通文件')
    return 普通读取目标(目标,信息)
