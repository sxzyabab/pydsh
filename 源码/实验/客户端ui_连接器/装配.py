'连接器页签的登记：一个控制器跟上宿主的两类变化'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .控制 import 连接器控制
lazy from .页面 import 连接器页
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['连接器界面插件']


class 连接器界面插件:
    '把连接器页签登记进插件页，并跟随组合包与服务器状态的变化'
    依赖=['slots','pluginManager']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        控制=连接器控制(上下文)

        def 订失效()->可调用:
            '先读一次，之后组合包或服务器状态一变就重读'
            控制.后台(控制.刷新)
            def 重读(*_忽略:object):
                '宿主事实变了，重读一次。重读在别的线程里跑'
                控制.后台(控制.刷新)
            拆=[
                上下文.监听('plugin-manager/changed',重读),
                上下文.监听('mcp-manager/status',重读),
            ]

            def 退订():
                '逐个退订'
                for 一项 in 拆:
                    一项()
            return 退订
        上下文.副作用(订失效,'ui-connectors: host invalidations')

        def 标签()->str:
            '页签上的中文'
            return '连接器'

        def 注入(*位置参数:object)->dict:
            '页签只拿控制器与关掉导入的动作'
            return {'控制器':控制}

        def 挂页签()->object:
            '登记连接器页签。等插件页声明它的页签槽'
            return 上下文.slots.register({
                'name':'plugins.tab',
                'id':'connectors',
                'label':标签,
                'inject':注入,
            },连接器页)

        上下文.slots.inject('plugins.tab',挂页签)

default=连接器界面插件
