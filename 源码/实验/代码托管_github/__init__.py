'为代码托管注册表登记 GitHub 提供方，通过宿主上的 GitHub CLI 读取拉取请求'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from .命令行 import 建立运行器
from .提供方 import 做成字典
from . import (
    网址,
    查询,
    评审,
    命令行,
    提供方,
    配置,
)
from .配置 import github配置
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['代码托管_github插件','github配置']


class 代码托管_github插件:
    '向代码托管注册 GitHub 提供方'
    依赖=['forge']
    Config=github配置

    def __init__(自身,上下文:上下文,配置值:github配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        部署配置=自身.配置值
        自身.上下文.forge.注册(做成字典(建立运行器(部署配置),部署配置.宿主,部署配置.最大输出字节))

default=代码托管_github插件
