'浏览器同步插件配置的类型与只读查找。插件只声明一份配置，客户端那一半经 apply 收到易失字段'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .配置引用 import (
    已同步配置引用,
    已同步配置服务,
    同步配置工具,
)

if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['包名','插件配置界面插件','已同步配置引用','已同步配置服务','同步配置工具']

包名='@deepseek-ai/dsh-client-config'


class 插件配置界面插件:
    '宿主这一半不做任何事。本包只提供类型与读取面'
    依赖=[]

    def __init__(自身,上下文:上下文,配置值:object=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        return

default=插件配置界面插件
