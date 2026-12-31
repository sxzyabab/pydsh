'界面记住的命令解释器。宿主发现结果决定这条路径现在还能不能用'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..异常 import 侧边栏终端错误
lazy from ...ui_入口 import 发起页
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['偏好工具','存储工具','日志工具','日志上下文']

命令解释器存储键='dsh.terminal.shell'#存储键，沿用已经写进浏览器的原文
日志上下文=[None]


class 存储工具:
    '取这一条调用所属页的浏览器存储'

    @staticmethod
    def 当前存储()->object|None:
        '这一条调用所属页的浏览器存储。后台调用没有页，就没有存储可碰'
        页面=发起页()
        if 页面 is None:
            return None
        return 页面.窗口.localStorage


class 日志工具:
    '把持久化失败交给日志'

    @staticmethod
    def 记日志(说明:str,错误:object):
        '持久化失败交给日志'
        日志上下文[0].日志.错误(说明,错误)


class 偏好工具:
    '读写记住的命令解释器路径'

    @staticmethod
    def 首选命令解释器()->str|None:
        '读取上次选择的命令解释器路径。没有页或存储不可用时为空'
        存储=存储工具.当前存储()
        if 存储 is None:#后台调用没有页
            return None
        try:#私密浏览或没有 localStorage
            return 存储.getItem(命令解释器存储键)
        except Exception as 存储不可用:
            return None#这次启动仍可用

    @staticmethod
    def 记住命令解释器(解释器路径:str):
        '记住选中的命令解释器。没有页或存储失败都不挡住这次启动'
        存储=存储工具.当前存储()
        if 存储 is None:#后台调用没有页
            return
        try:#没有存储或配额满了就跳过
            存储.setItem(命令解释器存储键,解释器路径)
        except Exception as 存储不可用:
            return#这次启动仍可用
