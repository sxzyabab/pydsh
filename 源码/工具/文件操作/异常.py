'''文件操作失败。领域类型用文件系统包那一套，本文件只做分类与构造。

工具结果上的 name 与 code 不在这里生成：操作异常离开模型工具的执行函数时，
由文件系统工具的边界从类型映射。本包把 errno 收成那些类型'''
from __future__ import annotations
lazy import errno
lazy from ...文件系统.文件系统 import (
    文件系统错误,路径不存在,不是普通文件,权限不足,读写失败,沙箱拒绝,
)

文件操作错误=文件系统错误

class 错误分类工具:
    'errno 失败、守卫拒绝与本包失败之间唯一的分类与构造处'

    @staticmethod
    def 构造(类型:type,消息:str,原因:object=None)->object:
        '本包失败的唯一构造点。原因挂到链上，类型自己不带码'
        错误=类型(消息)
        if 原因 is not None:
            错误.__cause__=原因
        return 错误

    @staticmethod
    def 描述(错误:object)->str:
        '''失败的可读原因。

        只取 errno 名与系统文案：OSError 的 str 会带上文件名，拼进消息就把本机绝对路径漏给了调用方
        '''
        if isinstance(错误,文件系统错误):
            return str(错误)
        if isinstance(错误,OSError) and 错误.errno is not None:
            return f'{errno.errorcode.get(错误.errno,"EIO")} {错误.strerror}'
        return type(错误).__name__

    @staticmethod
    def 是否缺失(错误:object)->bool:
        'ENOENT，以及父段是文件时给出的 ENOTDIR。NotADirectoryError 是 FileNotFoundError 的子类'
        return isinstance(错误,FileNotFoundError)

    @staticmethod
    def 是否权限(错误:object)->bool:
        'EACCES 与 EPERM。Python 把两者都收成 PermissionError'
        return isinstance(错误,PermissionError)

    @staticmethod
    def 分类(动词:str,展示:str,错误:object)->object:
        '''把 errno 失败收成文件系统类型。

        本包失败原样返回，非 errno 的缺陷也原样返回：缺陷不该被当成文件状态问题
        '''
        if isinstance(错误,文件系统错误):
            return 错误
        if not isinstance(错误,OSError):
            return 错误
        失败=f'不能{动词}「{展示}」'
        if isinstance(错误,FileNotFoundError):
            return 错误分类工具.构造(路径不存在,f'{失败}：不存在',错误)
        if isinstance(错误,PermissionError):
            return 错误分类工具.构造(权限不足,f'{失败}：没有权限',错误)
        if isinstance(错误,IsADirectoryError):
            return 错误分类工具.构造(不是普通文件,f'{失败}：不是普通文件',错误)
        return 错误分类工具.构造(读写失败,f'{失败}：{错误分类工具.描述(错误)}',错误)

    @staticmethod
    def 转换沙箱拒绝(错误:object)->object|None:
        '把文件守卫的策略拒绝收成沙箱拒绝，保留守卫原文'
        if not isinstance(错误,沙箱拒绝):
            return None
        return 错误分类工具.构造(沙箱拒绝,错误分类工具.描述(错误),错误)

    @staticmethod
    def 写入失败(展示:str,错误:object)->object:
        '发布阶段失败的分类：守卫拒绝、权限、其余 errno；没有 errno 的缺陷原样交回'
        拒绝=错误分类工具.转换沙箱拒绝(错误)
        if 拒绝 is not None:
            return 拒绝
        if 错误分类工具.是否权限(错误):
            return 错误分类工具.构造(权限不足,f'不能写入「{展示}」：没有权限',错误)
        if isinstance(错误,OSError):
            return 错误分类工具.构造(读写失败,f'不能写入「{展示}」：{错误分类工具.描述(错误)}',错误)
        return 错误
