from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import 配置
lazy from .配置 import 启动配置
lazy from ..子智能体 import 子智能体能力,可续运行创建规格,可续运行创建请求
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['子智能体_spawn_in_process插件','进程内启动提供方']

class 进程内启动提供方:
    '新鲜子体；不继承父对话'
    def __init__(自身,提供方名:str):
        '记下提供方名与能力'
        自身.名称=提供方名
        自身.能力=子智能体能力(True,True,True,True)
        自身.继承父上下文=False

    def 准备可续运行(自身,请求:可续运行创建请求|None=None)->可续运行创建规格:
        '准备可续运行规格。没有种子'
        return 可续运行创建规格()

class 子智能体_spawn_in_process插件:
    '加载 spawn 提供方'
    依赖=['subagents']
    Config=启动配置

    def __init__(自身,上下文:上下文,配置值:启动配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        自身.上下文.subagents.登记提供方(进程内启动提供方(自身.配置值.提供方名))

default=子智能体_spawn_in_process插件
