'''私有目录创建。POSIX 上用 0o700 限制属主；Windows 上不把 0o700 交给 mkdir/makedirs。

CPython 3.13 起，Windows 上的 os.mkdir/os.makedirs 收到 mode=0o700 会写一条受保护的
DACL：只授予 SYSTEM、Administrators 与 OWNER RIGHTS，并关闭继承。提权进程创建的目录
属主是 BUILTIN\\Administrators，OWNER RIGHTS 因此只落到管理员组，交互用户的普通令牌
随后连列举都被拒绝（WinError 5），而且子目录继续继承这条 ACL。Windows 改用父目录
继承的 ACL：用户主目录与临时区本就只授予当前用户与管理员。'''
from __future__ import annotations
import os

__all__=['私有目录模式','建私有目录','新建私有目录']

def 私有目录模式()->int|None:
    '传给 os.mkdir/os.makedirs 的私有目录模式；Windows 上为 None，不传 mode'
    return None if os.name=='nt' else 0o700

def 建私有目录(路径:str,存在即好:bool=True):
    '递归创建私有目录。存在即好为真时已有目录保持原样'
    模式=私有目录模式()
    if 模式 is None:
        os.makedirs(路径,exist_ok=存在即好)
    else:
        os.makedirs(路径,mode=模式,exist_ok=存在即好)

def 新建私有目录(路径:str):
    '新建单层私有目录；已存在时与 os.mkdir 一样抛 FileExistsError'
    模式=私有目录模式()
    if 模式 is None:
        os.mkdir(路径)
    else:
        os.mkdir(路径,模式)
