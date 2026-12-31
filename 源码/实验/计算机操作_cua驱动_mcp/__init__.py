from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...计算机操作.计算机操作 import 计算机操作提供方名
lazy from ...mcp import mcp客户端
lazy from .配置 import 驱动mcp配置
lazy from collections.abc import Callable as 可调用
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['计算机操作_cua驱动_mcp插件','驱动mcp配置']


class 计算机操作_cua驱动_mcp插件:
    '初始连接或发现失败则抛出并回滚'
    依赖=['computerUse','tools']
    Config=驱动mcp配置

    def __init__(自身,上下文:上下文,配置值:驱动mcp配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        连接={
            'command':配置值.command,
            'args':list(配置值.args),
            'transport':'stdio',
            'serverName':'cua-driver-mcp',
            'failOnStartupError':True,
        }
        if 配置值.reconnect is not None:
            连接['reconnect']=配置值.reconnect.model_dump(by_alias=True,exclude_none=True)
        if 配置值.toolCallTimeoutMs is not None:
            连接['toolCallTimeoutMs']=配置值.toolCallTimeoutMs
        子插件=None
        def 连接寿命()->可调用:
            '同一 effect 保序'
            nonlocal 子插件
            撤销=上下文.computerUse.登记(计算机操作提供方名('cua-driver-mcp'))
            子插件=上下文.启动插件(mcp客户端,连接)
            def 卸():
                '先子后登记'
                if hasattr(子插件,'dispose'):
                    子插件.dispose()
                撤销()
            return 卸
        上下文.副作用(连接寿命,'computer-use-cua-driver-mcp.connection')
        子插件.等待()#启动失败则抛出

default=计算机操作_cua驱动_mcp插件
