'即时通讯聊天的斜杠命令：/stop、/clear、/new、/status、/help 与配置过的 dsh 命令透传'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import 异常,文案,配置,命令
lazy from .异常 import 即时通讯会话命令错误
lazy from .配置 import 会话命令配置
lazy from .命令 import 会话命令

__all__=[
    '即时通讯会话命令插件','即时通讯会话命令错误',
]


class 即时通讯会话命令插件:
    '把会话命令挂在 im/message 最前面，命令不进派发会话'
    依赖=['im','commands','agents','storageDomain']
    Config=会话命令配置

    def __init__(自身,上下文:上下文,配置值:会话命令配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        服务=会话命令(上下文,自身.配置值)
        服务.启动()

        def 监听(参数:dict,下一:可调用)->object:
            '瀑布最前端：命令先过这里'
            return 服务.处理(参数,下一)
        上下文.监听('im/message',监听,{'前置':True})

        def 寿命():
            '拆插件时先撤监听，再关回执存储'
            def 拆除():
                服务.关闭()
            return 拆除
        上下文.副作用(寿命,'im-session-commands')

default=即时通讯会话命令插件
