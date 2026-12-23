'浏览器侧登记密钥规则和遮挡节点'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from .密钥规则 import 创建密钥规则
from .密钥文本 import 呈现
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['密钥掩码界面插件']


class 密钥掩码界面插件:
    '把密钥规则登记进用户文本，并在文本节点槽上挂遮挡显示'
    依赖=['slots','uiConversation']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        上下文.uiConversation.userText.register(创建密钥规则())

        def 登记节点()->object:
            '用户文本节点槽出现后再挂。secret 是上游节点 id'
            return 上下文.slots.register({
                'name':'conversation.user.text.node',#上游槽名
                'key':'secret',#上游 UserText 节点 id
                'priority':100,#与上游登记相同的优先级
            },呈现)

        #回调交给槽位，等声明出现。不许用 lambda，所以留这个函数
        上下文.slots.inject('conversation.user.text.node',登记节点)

default=密钥掩码界面插件
