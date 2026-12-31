from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..助手.回退 import 未知回退定义
lazy from ..回合.回合尾 import 回合尾会话节点
lazy from ..回合.回合错 import 回合错定义
lazy from ..回合.回合过程 import 回合过程会话节点
lazy from ..回合.回合最大令牌 import 回合最大令牌定义
lazy from ..工具与命令.工具节点 import 工具会话节点
lazy from ..工具与命令.压缩 import 压缩定义
lazy from ..助手.助手 import 助手会话节点
lazy from .收件箱 import 收件箱拼接
lazy from ..工具与命令.命令 import 命令定义
lazy from ..工具与命令.消息 import 开发者消息定义,消息定义
lazy from ..助手.请求提示 import 请求提示会话节点,系统消息会话节点
lazy from ..回合.过程组 import 过程组定义
lazy from ..快照.聊天快照构建器 import 聊天快照构建器
lazy from .重试 import 重试定义
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['会话节点登记']


class 会话节点登记:
    '登记聊天业务定义和目标构建器'
    @staticmethod
    def 登记会话节点(上下文:上下文):
        '登记聊天业务定义和目标构建器'
        def 检视系统提示(先前:object,事件:object)->object:
            '交给会话服务解释系统提示'
            return 上下文.uiConversation.inspectSystemPrompt(先前,事件)

        def 检视请求提示(先前:object,事件:object,系统:object=None)->object:
            '交给会话服务解释请求头提示'
            return 上下文.uiConversation.inspectRequestPrompt(先前,事件,系统)

        上下文.uiConversation.events.register(收件箱拼接.收件箱定义('next-step'))
        上下文.uiConversation.events.register(收件箱拼接.收件箱定义('next-turn'))
        上下文.uiConversation.events.register(消息定义)
        上下文.uiConversation.events.register(开发者消息定义)
        上下文.uiConversation.events.register(系统消息会话节点.系统消息定义(检视系统提示))
        上下文.uiConversation.events.register(请求提示会话节点.请求提示定义(检视请求提示))
        助手会话节点.登记助手会话节点(上下文)
        回合过程会话节点.登记回合过程(上下文)
        工具会话节点.登记工具会话节点(上下文)
        上下文.uiConversation.events.register(命令定义)
        上下文.uiConversation.events.register(压缩定义)
        上下文.uiConversation.events.register(重试定义)
        上下文.uiConversation.events.register(回合错定义)
        上下文.uiConversation.events.register(回合最大令牌定义)
        回合尾会话节点.登记回合尾会话节点(上下文)
        上下文.uiConversation.events.registerFallback(未知回退定义)
        聊天快照构建器.登记聊天会话视图(上下文)
        上下文.uiConversation.groups.register(过程组定义)
