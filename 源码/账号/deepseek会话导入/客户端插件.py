'把导入行挂到通用设置的条目槽'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .ui_导入会话 import 导入会话行
if 仅类型检查:
    from ...依赖.cordis import 上下文
__all__=['deepseek会话导入界面插件']


class deepseek会话导入界面插件:
    '等通用设置声明条目槽之后挂上导入行'
    依赖=['slots','deepseekChatImport','workspaceRegistry','sessions']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '等通用设置声明条目槽之后挂上导入行'
        上下文=自身.上下文

        def 注入(*位置参数:object)->dict:
            '导入行直接调用宿主服务和工作区注册表'
            return {
                '导入服务':上下文.deepseekChatImport,
                '工作区注册表':上下文.workspaceRegistry,
                '会话存储':上下文.sessions,
            }

        def 登记()->object:
            '槽位声明之后才登记这一条'
            return 上下文.slots.register({
                'name':'settings.general.item',
                'id':'deepseek-chat-import',
                'order':92,
                'inject':注入,
            },导入会话行)

        上下文.slots.inject('settings.general.item',登记)

default=deepseek会话导入界面插件
