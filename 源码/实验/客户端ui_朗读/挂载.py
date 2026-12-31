'''朗读界面的槽位登记：回复动作条上的朗读按钮、输入栏上方的提示，以及组合包详情里的设置。

三者共用同一份阅读器与同一份可用性读口，所以一次只有一条回复在读，按钮与设置看到的阶段也一致。
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .阅读器 import 阅读器
lazy from .状态 import 朗读状态,朗读变了
lazy from .动作 import 朗读动作
lazy from .提示 import 朗读提示
lazy from .设置 import 朗读设置
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...实验.朗读 import 朗读服务

__all__=['组合包名','朗读界面插件']

组合包名='@deepseek-ai/dsh-read-aloud-bundle'#组合包详情与激活槽的键


class 朗读界面插件:
    '可选朗读的浏览器半边：动作条按钮、输入栏提示与组合包详情'
    依赖=['readAloud','slots']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '建阅读器与可用性读口，再登记三个槽'
        上下文=自身.上下文
        服务=上下文.readAloud
        状态=朗读状态(服务.当前状态)

        def 读服务()->朗读服务:
            '宿主朗读服务。界面所有请求都经过这一处'
            return 服务

        阅读器实例=阅读器(上下文,读服务,状态)

        def 登记拆除()->可调用:
            '插件卸载时停掉朗读与试听'
            return 阅读器实例.拆除
        上下文.副作用(登记拆除,'read-aloud: reader')

        def 叫醒(*_位置参数:object):
            '宿主事实变了，所有朗读控件重画一次'
            上下文.广播(朗读变了)
        #这些事实一变，能不能读、有哪些音色就可能变
        上下文.监听('credentials/record-updated',叫醒)
        上下文.监听('credentials/reference-updated',叫醒)
        上下文.监听('internal/service',叫醒)
        上下文.监听('settings/document-updated',叫醒)
        上下文.监听('deepseek-account/session-expired',叫醒)

        def 注入动作(会话标识:str,*位置参数:object)->dict:
            '动作条上的朗读按钮：会话、消息与两份共享状态'
            return {'会话标识':会话标识,'阅读器':阅读器实例,'朗读状态':状态}

        def 登记动作()->object:
            '等助手动作槽出现再登记朗读按钮'
            return 上下文.slots.register({
                'name':'conversation.chat.assistant-actions',
                'id':'read-aloud',
                'order':20,#排在赞踩之后
                'inject':注入动作,
            },朗读动作)
        上下文.slots.inject('conversation.chat.assistant-actions',登记动作)

        def 注入提示(会话标识:str,*位置参数:object)->dict:
            '输入栏上方的提示：只要会话与阅读器'
            return {'会话标识':会话标识,'阅读器':阅读器实例}

        def 登记提示()->object:
            '等输入叠层槽出现再登记朗读提示'
            return 上下文.slots.register({
                'name':'conversation.input.overlay',
                'id':'read-aloud-notice',
                'order':3,
                'inject':注入提示,
            },朗读提示)
        上下文.slots.inject('conversation.input.overlay',登记提示)

        def 注入设置(*位置参数:object)->dict:
            '组合包详情里的朗读设置：音色、试听与说明'
            return {'阅读器':阅读器实例,'朗读状态':状态}

        def 登记设置()->object:
            '等组合包配置槽出现再登记朗读设置'
            return 上下文.slots.register({
                'name':'plugins.bundle.config',
                'key':组合包名,
                'inject':注入设置,
            },朗读设置)
        上下文.slots.inject('plugins.bundle.config',登记设置)
