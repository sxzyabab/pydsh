'启动子进程与子进程共用的继承字节通道协议'
from __future__ import annotations
lazy import os

__all__=('子进程控制描述符','子进程控制环境','打开继承控制通道')

子进程控制描述符=7#为可选子进程控制通道保留的子描述符
子进程控制环境='DSH_SUBPROCESS_CONTROL'#Node 子进程执行应用代码前消费的私有启动标记

def 打开继承控制通道()->object:
    '消费启动标记并打开 fd 7。缺失、非法或打不开则抛错'
    if 子进程控制环境 not in os.environ:
        raise RuntimeError('子进程控制通道没有被继承')
    标记=os.environ[子进程控制环境]
    del os.environ[子进程控制环境]
    if 标记!='pipe':
        raise RuntimeError('子进程控制通道没有被继承')
    return os.fdopen(子进程控制描述符,'r+b',buffering=0)
