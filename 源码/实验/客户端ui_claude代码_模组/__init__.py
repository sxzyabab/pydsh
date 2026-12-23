'Claude Code 模组条带的宿主标记；浏览器条带由 挂载.登记界面 登记'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from . import 挂载,条带,样式_条带
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['挂载','条带','Claude代码模组界面插件']


class Claude代码模组界面插件:
    '登记条带到输入停靠。宿主画面流由 挂载 管理'
    依赖=['claudeCodeMods','sessionController','slots']#浏览器要的服务

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        挂载.登记界面(自身.上下文)

default=Claude代码模组界面插件
