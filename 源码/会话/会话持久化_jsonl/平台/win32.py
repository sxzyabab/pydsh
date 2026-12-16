'JSONL 后端的 Windows 耐久命名空间辅助（ctypes 最小 MoveFileEx）'
import ctypes
import errno
import os
import sys
from ctypes import wintypes

__all__=['发布新文件视窗','是否目标已存在','MOVEFILE_WRITE_THROUGH']

MOVEFILE_WRITE_THROUGH=0x00000008#写穿标志
ERROR_FILE_EXISTS=80
ERROR_ALREADY_EXISTS=183

def _映射错误名(win32码):
    '把常见 Win32 错误码映射成 errno 风格字符串'
    if win32码 in (2,3):#未找到
        return 'ENOENT'
    if win32码==5:#访问拒绝
        return 'EACCES'
    if win32码==17:#非同设备
        return 'EXDEV'
    if win32码==32:#共享冲突
        return 'EBUSY'
    if win32码 in (ERROR_FILE_EXISTS,ERROR_ALREADY_EXISTS):
        return 'EEXIST'
    if win32码==123:#无效名
        return 'EINVAL'
    return 'EIO'

def _扩展路径(路径):
    '为长路径准备 Win32 宽字符路径'
    绝对=os.path.abspath(路径)
    if 绝对.startswith('\\\\?\\'):
        return 绝对
    if 绝对.startswith('\\\\'):
        return '\\\\?\\UNC\\'+绝对[2:]
    return '\\\\?\\'+绝对

def 发布新文件视窗(暂存路径,替换):
    '以 MOVEFILE_WRITE_THROUGH 把已同步暂存发布到最终名；目标不得已存在'
    if sys.platform!='win32':
        raise OSError('publishNewFileWin32 只能在 win32 上调用')
    内核=ctypes.WinDLL('kernel32',use_last_error=True)
    移动=内核.MoveFileExW
    移动.argtypes=[wintypes.LPCWSTR,wintypes.LPCWSTR,wintypes.DWORD]
    移动.restype=wintypes.BOOL
    源=_扩展路径(暂存路径)
    目标=_扩展路径(替换)
    成功=移动(源,目标,MOVEFILE_WRITE_THROUGH)
    if 成功:
        return
    错误码=ctypes.get_last_error()
    码名=_映射错误名(错误码)
    消息=f'MoveFileExW {码名} (Win32 {错误码}): {暂存路径} -> {替换}'
    if 错误码 in (ERROR_FILE_EXISTS,ERROR_ALREADY_EXISTS):
        错误=FileExistsError(errno.EEXIST,消息)
    elif 错误码 in (2,3):
        错误=FileNotFoundError(errno.ENOENT,消息)
    elif 错误码==5:
        错误=PermissionError(errno.EACCES,消息)
    elif 错误码==17:
        错误=OSError(errno.EXDEV,消息)
    elif 错误码==32:
        错误=OSError(errno.EBUSY,消息)
    elif 错误码==123:
        错误=OSError(errno.EINVAL,消息)
    else:
        错误=OSError(errno.EIO,消息)
    错误.winerror=错误码
    错误.filename=暂存路径
    错误.filename2=替换
    raise 错误

def 是否目标已存在(错误):
    '文件系统冲突是否表示目标已存在'
    if isinstance(错误,FileExistsError):
        return True
    if isinstance(错误,OSError) and 错误.winerror in (ERROR_FILE_EXISTS,ERROR_ALREADY_EXISTS):
        return True
    return False
