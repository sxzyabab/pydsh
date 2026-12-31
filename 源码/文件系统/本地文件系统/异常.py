'''本地文件系统失败。

配置非法是值错误。Win32 失败直接交回标准库的 OSError 子类，
调用方用 FileNotFoundError、PermissionError 判断，不再往异常上挂 code'''
from __future__ import annotations
lazy import errno

class 本地文件系统错误(ValueError):
    '本地文件系统配置非法'

#Win32 错误码。只用于选 OSError 子类，不进入领域异常
错误文件未找到=2
错误路径未找到=3
错误访问被拒绝=5

class Win32错误工具:
    '按 Win32 码选标准库异常类型。码只在选类型时出现，不进领域异常'

    @staticmethod
    def 系统错误(系统调用:str,win32码:int,路径:str)->OSError:
        '按 Win32 码交回 FileNotFoundError、PermissionError 或 OSError'
        if win32码==错误文件未找到 or win32码==错误路径未找到:
            return FileNotFoundError(errno.ENOENT,f'{系统调用} ENOENT (Win32 {win32码}): {路径}')
        if win32码==错误访问被拒绝:
            return PermissionError(errno.EACCES,f'{系统调用} EACCES (Win32 {win32码}): {路径}')
        return OSError(errno.EIO,f'{系统调用} EIO (Win32 {win32码}): {路径}')
