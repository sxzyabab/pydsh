'作曲家上的权限席。说出这一分享的档，不能改'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..分享选项 import 分享选项工具
lazy from .查看者状态 import 查看者变了
lazy from .ui_查看者席位 import 席位描述,查看者席位优先级
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ..查看者能力 import 查看者能力

__all__=['查看者权限插件','档文案','查看者权限席位']


def 档文案(能力:查看者能力,译函数:object)->str:
    '还没确认就说没确认，不把最窄的档说成分享的回答'
    if 能力.未确认 is True:
        return 分享选项工具.获取文案(译函数,'viewer.permission.unconfirmed')
    模式=能力.模式 or 'view'
    return 分享选项工具.获取文案(译函数,'dialog.sessionMode.'+模式)


class 查看者权限插件:
    '用分享自己的档填上作曲家的权限席'
    依赖=['slots']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        查看者页=上下文.get('liveshareViewerPage',False)

        def 挂(范围:object):
            '等槽位'

            def 注入(会话标识:object,*位置参数:object)->dict:
                '这一页的查看状态，不看会话标识'
                会话标识=None
                return {'查看者':查看者页}

            def 登记()->object:
                '登记到默认名次下面'
                return 范围.slots.register({
                    'name':'conversation.input.permission',
                    'priority':查看者席位优先级,
                    'inject':注入,
                },查看者权限席位)

            范围.slots.inject('conversation.input.permission',登记)

        上下文.依赖启动(['slots'],挂)

default=查看者权限插件


class 查看者权限席位(组件):
    '权限席是标签'
    需要页面能力=True
    必需份额=('查看者',)
    __监听事件__=(查看者变了,)

    def 渲染(自身)->object:
        '档位文案走 dialog.sessionMode，席不能点'
        属性=自身.属性
        能力=属性['查看者'].读快照().能力
        译函数=属性.get('t')
        return 席位描述(
            'permission',档文案(能力,译函数),
            分享选项工具.获取文案(译函数,'viewer.permission.title'),
            分享选项工具.获取文案(译函数,'viewer.permission.locked'),True,
        )
