from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .异常 import 命令错误
lazy from . import (
    约定,
    解析,
    呈现,
    选项组,
    弹出层,
    目录,
    服务,
    弹出选择视图,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '约定','解析','呈现','选项组','弹出层','目录','服务','弹出选择视图',
    '命令界面插件',
]


class 命令界面插件:
    '登记命令运行时，再把弹出壳放进输入叠层'
    依赖=['inputTriggers','sessions','commands','agents']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        上下文.启动插件(服务.命令界面运行时)

        def 叠层就绪(作用域:上下文,配置:object=None):
            '槽位、命令界面和会话都在之后登记弹出'
            命令=作用域.commandUi
            会话=作用域.获取服务('sessions')

            def 登记弹层()->object:
                '按会话解析弹出注入'

                def 注入面(会话标识:str,*位置参数:object)->dict:
                    '没有作用域就抛出。有则交出这场会话的弹出'
                    作用=会话.scope(会话标识)
                    if 作用 is None:
                        raise 命令错误('ui-commands: session "'+str(会话标识)+'" resolved no scope')
                    弹出=命令.popupFor(作用)
                    return {
                        'popup':弹出,
                    }
                return 作用域.slots.register({
                    'name':'conversation.input.overlay',
                    'id':'command-popup',
                    'order':1,
                    'inject':注入面,
                },弹出选择视图.弹出选择视图)
            作用域.slots.inject('conversation.input.overlay',登记弹层)
        上下文.依赖启动(['slots','commandUi','sessions'],叠层就绪)
