'私有可执行引导：一次分发已打包的 SSH 辅助'
from __future__ import annotations
lazy import os,sys
lazy from ..ssh import 入口工具
lazy from . import 异常
lazy from .异常 import ssh助手运行时错误

__all__=['ssh助手运行时错误','运行ssh助手运行时']

def 运行ssh助手运行时():
    '必须从已打包的可执行文件运行。没有运行器选择时跑 SSH 辅助'
    if not hasattr(sys,'frozen'):
        raise ssh助手运行时错误('SSH 助手运行时必须从已打包的可执行文件运行')
    选择=os.environ.pop('DSH_SUBPROCESS_RUNNER',None)#读后删掉，缺席就是没有选择
    if 选择 is not None:
        raise ssh助手运行时错误('SSH 助手运行时没有子进程运行器入口')
    入口工具.主入口()
