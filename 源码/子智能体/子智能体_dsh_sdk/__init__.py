from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import 配置
lazy from .配置 import sdk配置
lazy from ..子智能体 import 工作目录工具,子智能体能力,子智能体启动请求
lazy from .运行 import 启动sdk运行
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .运行 import sdk运行

__all__=['子智能体_dsh_sdk插件','dshSdk提供方']


class dshSdk提供方:
    '进程外 SDK 子体；不继承父对话'
    def __init__(自身,规格:sdk配置):
        '记下提供方名、能力与运行规格'
        自身.名称=规格.提供方名
        自身.能力=子智能体能力(True,False,False,False)#只支持路由选项
        自身.继承父上下文=False
        自身._规格=规格

    def 启动(自身,请求:子智能体启动请求)->sdk运行:
        '启动 SDK 一次性跑。工作目录来自服务；推理力度按请求覆盖实例默认'
        覆盖={'工作目录':工作目录工具.断言可用('subagent-dsh-sdk','child cwd',请求.工作目录)}
        选项=请求.智能体选项 if 请求.智能体选项 is not None else {}
        if type(选项) is dict:
            if 选项.get('provider') is not None:
                覆盖['提供方']=选项['provider']
            if 选项.get('model') is not None:
                覆盖['模型']=选项['model']
            if 选项.get('reasoningEffort') is not None:
                覆盖['推理力度']=选项['reasoningEffort']
            if 选项.get('maxTokens') is not None:
                覆盖['最大令牌']=选项['maxTokens']
        return 启动sdk运行(请求,自身._规格.model_copy(update=覆盖))


class 子智能体_dsh_sdk插件:
    '加载 SDK 提供方'
    依赖=['subagents']
    Config=sdk配置

    def __init__(自身,上下文:上下文,配置值:sdk配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        自身.上下文.subagents.登记提供方(dshSdk提供方(自身.配置值))

default=子智能体_dsh_sdk插件
