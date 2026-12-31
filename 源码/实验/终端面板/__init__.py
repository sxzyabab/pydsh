'把智能体终端开到用户看得到的侧栏里'
lazy from . import (
    后端,
    工具,
    配置 as 配置模块,
    终端面板,
)
lazy from .配置 import 终端面板部署
lazy from .终端面板 import 终端面板插件,说明

__all__=['终端面板插件','说明','终端面板部署']

default=终端面板插件
