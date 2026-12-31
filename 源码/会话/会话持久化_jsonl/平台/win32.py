'JSONL 后端的 Windows 耐久命名空间辅助（ctypes 最小 MoveFileEx）'
from __future__ import annotations
lazy import ctypes
lazy import errno
lazy import os
lazy import sys
lazy from ctypes import wintypes

__all__=['MOVEFILE_WRITE_THROUGH','视窗发布工具']

MOVEFILE_WRITE_THROUGH=0x00000008#写穿标志
ERROR_FILE_EXISTS=80
ERROR_ALREADY_EXISTS=183

_错误表={
    2:(FileNotFoundError,errno.ENOENT),
    3:(FileNotFoundError,errno.ENOENT),
    5:(PermissionError,errno.EACCES),
    17:(OSError,errno.EXDEV),
    32:(OSError,errno.EBUSY),
    ERROR_FILE_EXISTS:(FileExistsError,errno.EEXIST),
    ERROR_ALREADY_EXISTS:(FileExistsError,errno.EEXIST),
    123:(OSError,errno.EINVAL),
}#Win32 错误码到内置异常类型与 errno 值的映射


class 视窗发布工具:
    '用 MoveFileExW 把已同步暂存发布到最终名，并把 Win32 错误码译成 OSError'

    @staticmethod
    def 发布新文件(暂存路径:str,替换:str):
        '以 MOVEFILE_WRITE_THROUGH 发布；目标不得已存在'
        if sys.platform!='win32':
            raise OSError('publishNewFileWin32 只能在 win32 上调用')
        内核=ctypes.WinDLL('kernel32',use_last_error=True)
        移动=内核.MoveFileExW
        移动.argtypes=[wintypes.LPCWSTR,wintypes.LPCWSTR,wintypes.DWORD]
        移动.restype=wintypes.BOOL
        源=视窗发布工具._扩展路径(暂存路径)
        目标=视窗发布工具._扩展路径(替换)
        if 移动(源,目标,MOVEFILE_WRITE_THROUGH):
            return
        错误码=ctypes.get_last_error()
        异常类型,码值=_错误表.get(错误码,(OSError,errno.EIO))
        错误=异常类型(码值,f'MoveFileExW {errno.errorcode[码值]} (Win32 {错误码})')
        错误.winerror=错误码#路径只挂属性，不进文案
        错误.filename=暂存路径
        错误.filename2=替换
        raise 错误

    @staticmethod
    def _扩展路径(路径:str)->str:
        '为长路径准备 Win32 宽字符路径'
        绝对=os.path.abspath(路径)
        if 绝对.startswith('\\\\?\\'):
            return 绝对
        if 绝对.startswith('\\\\'):
            return '\\\\?\\UNC\\'+绝对[2:]
        return '\\\\?\\'+绝对
