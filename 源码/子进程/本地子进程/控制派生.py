'显式请求的继承控制管在父侧的装配'
from __future__ import annotations
lazy from ..子进程 import 子进程控制环境,子进程控制描述符
lazy from ..子进程.类型 import 进程环境

__all__=('控制派生工具',)

class 控制派生工具:
    '继承控制管在父侧的管道读取与环境标记'

    @staticmethod
    def 控制管道(孩子:object,控制:str|None=None)->object|None:
        '读取 Node 风格 stdio 元组里的可选额外管。未请求或原生启动失败则缺席'
        if 控制!='pipe':
            return None
        if hasattr(孩子,'stdio'):
            流表=孩子.stdio
            if 子进程控制描述符<len(流表):
                return 流表[子进程控制描述符]
            return None
        if hasattr(孩子,'控制'):#本包句柄把父端直接挂在控制上
            return 孩子.控制
        return None

    @staticmethod
    def 控制环境(环境:进程环境,控制:str|None=None)->进程环境:
        '拒绝调用方覆盖后，在新子环境上盖私有标记'
        条目=[]
        for 环境键,环境值 in 环境.项:
            if 环境键.upper()==子进程控制环境 and 环境值 is not None:#调用方占用了保留名
                raise RuntimeError(子进程控制环境+' 保留给子进程控制通道装配')
            条目.append((环境键,环境值))
        if 控制=='pipe':
            条目.append((子进程控制环境,'pipe'))
        return 进程环境(tuple(条目))
