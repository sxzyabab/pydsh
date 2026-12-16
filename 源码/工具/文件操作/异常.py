'''文件操作失败。领域类型用文件系统包那一套，本文件只做分类与构造。

工具结果上的 name 与 code 不在这里生成：操作异常离开模型工具的执行函数时，
由文件系统工具的边界从类型映射。本包把 errno 收成那些类型'''
import errno
from ...文件系统.文件系统 import (
    文件系统错误,路径不存在,不是普通文件,权限不足,读写失败,
)

文件操作错误=文件系统错误

def 构造失败(类型,消息,原因=None):
    '本包失败的唯一构造点。原因挂到链上，类型自己不带码'
    错误=类型(消息)
    if 原因 is not None:
        错误.__cause__=原因
    return 错误

def 转为文件操作错误(错误):
    '''已经是文件系统失败的原样交回。

    没有类型的缺陷也原样交回，不把缺陷当成文件状态问题'''
    return 错误

def 描述错误(错误):
    '''失败的可读原因。

    只取 errno 名与系统文案：OSError 的 str 会带上文件名，拼进消息就把本机绝对路径漏给了调用方
    '''
    if isinstance(错误,文件系统错误):
        return str(错误)
    if isinstance(错误,OSError) and 错误.errno is not None:
        return f'{errno.errorcode.get(错误.errno,"EIO")} {错误.strerror}'
    return type(错误).__name__

def 是否缺失错误(错误):
    'ENOENT，以及父段是文件时给出的 ENOTDIR。NotADirectoryError 是 FileNotFoundError 的子类'
    return isinstance(错误,FileNotFoundError)

def 是否权限错误(错误):
    'EACCES 与 EPERM。Python 把两者都收成 PermissionError'
    return isinstance(错误,PermissionError)

def 分类错误(动词,展示,错误):
    '''把 errno 失败收成文件系统类型。

    本包失败原样返回，非 errno 的缺陷也原样返回：缺陷不该被当成文件状态问题
    '''
    if isinstance(错误,文件系统错误):
        return 错误
    if not isinstance(错误,OSError):
        return 错误
    失败=f'不能{动词}「{展示}」'
    if isinstance(错误,FileNotFoundError):
        return 构造失败(路径不存在,f'{失败}：不存在',错误)
    if isinstance(错误,PermissionError):
        return 构造失败(权限不足,f'{失败}：没有权限',错误)
    if isinstance(错误,IsADirectoryError):
        return 构造失败(不是普通文件,f'{失败}：不是普通文件',错误)
    return 构造失败(读写失败,f'{失败}：{描述错误(错误)}',错误)
