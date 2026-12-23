'原子本地文件替换所用的 Windows 安全描述符辅助'
from __future__ import annotations
import os
import ctypes
from ctypes import wintypes
from dataclasses import dataclass
from .异常 import Win32错误工具

DACL安全信息=0x00000004
保护DACL安全信息=0x80000000

@dataclass
class Win32绑定:
    '这一进程里加载好的三个 Win32 调用和获取最后错误。装的是 ctypes 可调用，按运行态处理'
    获取文件安全:object
    设文件安全:object
    替换文件:object
    获取最后错误:object

class Win32安全描述符工具:
    '''按路径读写自相对 DACL，以及用 ReplaceFileW 替换文件。

    三个 Win32 调用每进程只加载一次，加载结果存在类属性上'''
    绑定=None

    @staticmethod
    def 转命名空间路径(路径:str)->str:
        'Windows 绝对路径加上 \\\\?\\ 前缀。已经带设备前缀或不是 Windows 时原样返回'
        if os.name!='nt':
            return 路径
        绝对=os.path.abspath(路径)
        if 绝对.startswith('\\\\?\\') or 绝对.startswith('\\\\.\\'):
            return 绝对
        if 绝对.startswith('\\\\'):
            return '\\\\?\\UNC\\'+绝对[2:]
        return '\\\\?\\'+绝对

    @staticmethod
    def 获取绑定()->Win32绑定:
        '加载 kernel32 和 advapi32，每个进程只加载一次'
        if Win32安全描述符工具.绑定 is not None:
            return Win32安全描述符工具.绑定
        内核32=ctypes.WinDLL('kernel32',use_last_error=True)
        安全32=ctypes.WinDLL('advapi32',use_last_error=True)
        获取文件安全=安全32.GetFileSecurityW
        获取文件安全.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.LPVOID,wintypes.DWORD,ctypes.POINTER(wintypes.DWORD)]
        获取文件安全.restype=wintypes.BOOL
        设文件安全=安全32.SetFileSecurityW
        设文件安全.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.LPVOID]
        设文件安全.restype=wintypes.BOOL
        替换文件W=内核32.ReplaceFileW
        替换文件W.argtypes=[wintypes.LPCWSTR,wintypes.LPCWSTR,wintypes.LPCWSTR,wintypes.DWORD,wintypes.LPVOID,wintypes.LPVOID]
        替换文件W.restype=wintypes.BOOL

        def 调用获取文件安全(路径:str,请求信息:int,描述符:bytearray|None,长度:int)->tuple:
            '读安全描述符。返回是否成功，以及 Win32 写回的所需字节数'
            需要=wintypes.DWORD(0)
            指针=None
            缓冲=None
            if 描述符 is not None:
                缓冲=ctypes.create_string_buffer(bytes(描述符),长度)
                指针=缓冲
            成功=获取文件安全(路径,请求信息,指针,长度,ctypes.byref(需要))
            if 缓冲 is not None and isinstance(描述符,bytearray):
                取出=缓冲.raw[:长度]
                描述符[:len(取出)]=取出
            return bool(成功),需要.value

        def 调用设文件安全(路径:str,安全信息:int,描述符:bytes)->bool:
            '写入安全描述符。成功为真'
            缓冲=ctypes.create_string_buffer(bytes(描述符),len(描述符))
            return bool(设文件安全(路径,安全信息,缓冲))

        def 调用替换文件(被替换:str,替换:str,备份:str|None,标志:int,排除:object,保留:object)->bool:
            '调用 ReplaceFileW。成功为真'
            return bool(替换文件W(被替换,替换,备份,标志,排除,保留))
        Win32安全描述符工具.绑定=Win32绑定(调用获取文件安全,调用设文件安全,调用替换文件,ctypes.get_last_error)
        return Win32安全描述符工具.绑定

    @staticmethod
    def 读取文件Dacl(路径:str)->bytes:
        '读取文件的自相对 DACL。先问所需长度，再按那个长度读取'
        接口=Win32安全描述符工具.获取绑定()
        本地路径=Win32安全描述符工具.转命名空间路径(路径)
        成功,所需=接口.获取文件安全(本地路径,DACL安全信息,None,0)
        if 所需==0:
            raise Win32错误工具.系统错误('GetFileSecurityW',接口.获取最后错误(),路径)
        描述符=bytearray(所需)
        成功,所需=接口.获取文件安全(本地路径,DACL安全信息,描述符,len(描述符))
        if not 成功:
            raise Win32错误工具.系统错误('GetFileSecurityW',接口.获取最后错误(),路径)
        return bytes(描述符[:所需])

    @staticmethod
    def 复制文件Dacl(源路径:str,目标路径:str):
        '把源文件的 DACL 复制到目标，并加上不被父目录继承的保护标志'
        描述符=Win32安全描述符工具.读取文件Dacl(源路径)
        接口=Win32安全描述符工具.获取绑定()
        信息=(DACL安全信息|保护DACL安全信息)&0xFFFFFFFF
        if not 接口.设文件安全(Win32安全描述符工具.转命名空间路径(目标路径),信息,描述符):
            raise Win32错误工具.系统错误('SetFileSecurityW',接口.获取最后错误(),目标路径)

    @staticmethod
    def 替换文件(被替换:str,替换:str):
        '用 ReplaceFileW 替换文件，保留被替换文件的 ACL'
        接口=Win32安全描述符工具.获取绑定()
        if not 接口.替换文件(Win32安全描述符工具.转命名空间路径(被替换),Win32安全描述符工具.转命名空间路径(替换),None,0,None,None):
            raise Win32错误工具.系统错误('ReplaceFileW',接口.获取最后错误(),被替换)
