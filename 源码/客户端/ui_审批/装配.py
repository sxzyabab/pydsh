'浏览器里的审批：固定快捷键，并消费作用域里的审批瀑布'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import threading
lazy from .异常 import 审批委托#委托标记
lazy from .审批面板 import 审批面板,详情槽
lazy from .约定 import 待决审批,审批呈现
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['审批界面插件']

撰写链槽='conversation.composer'#审批面板占撰写链


class 审批界面插件:
    '安装审批的固定快捷键，以及作用域里的审批瀑布'
    依赖=['sessions','uiSession','slots']#所需服务

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '快捷键、撰写链与瀑布三处一起装上'
        上下文=自身.上下文
        自身.装快捷键(上下文)
        登记待处理=上下文.uiSession.登记待处理交互(自身.读优先级)
        自身.登记撰写链(上下文)
        上下文.监听('approval/request',自身.造监听(登记待处理))

    @staticmethod
    def 读优先级(_交互:object)->int:
        '和其它待处理交互同一级'
        return 0

    @staticmethod
    def 装快捷键(上下文:上下文):
        '快捷键服务起来之后，登记允许和拒绝的固定参考'

        def 允许标签()->str:
            '快捷键上显示允许一次'
            return '允许一次'#中文表原文

        def 拒绝标签()->str:
            '快捷键上显示拒绝'
            return '拒绝'#中文表原文

        def 装(范围:上下文):
            '两个固定键都挂在这个依赖作用域的副作用上'

            def 登记允许()->object:
                '登记允许一次的固定快捷键'
                return 范围.shortcuts.registerFixed({
                    'id':'approval.allow',
                    'label':允许标签,
                    'keys':['Enter'],
                    'bindings':[{'code':'Enter','modifiers':[]}],#物理键，和显示键分开
                    'group':'approval',
                })
            范围.副作用(登记允许,'ui-approval: fixed allow reference')

            def 登记拒绝()->object:
                '登记拒绝的固定快捷键'
                return 范围.shortcuts.registerFixed({
                    'id':'approval.reject',
                    'label':拒绝标签,
                    'keys':['Esc'],
                    'bindings':[{'code':'Escape','modifiers':[]}],#物理键是 Escape，显示写成 Esc
                    'group':'approval',
                })
            范围.副作用(登记拒绝,'ui-approval: fixed reject reference')

        上下文.依赖启动(['shortcuts'],装)

    @staticmethod
    def 登记撰写链(上下文:上下文):
        '撰写链声明之后，把审批面板登记进去'

        def 选择(属性:dict)->待决审批|None:
            '只选中待决审批'
            待=属性.get('pendingInteraction')
            if isinstance(待,待决审批):
                return 待
            return None

        def 注入(*_位置参数:object)->dict:
            '审批面板不要额外份额'
            return {}

        def 登记()->object:
            '撰写链声明之后，把审批面板登记进去'
            return 上下文.slots.register({
                'name':撰写链槽,
                'priority':1,#高于输入栏
                'select':选择,
                'inject':注入,
                'children':{
                    详情槽:{'kind':'single','scope':'session'},
                },
            },审批面板)

        上下文.slots.inject(撰写链槽,登记)

    def 造监听(自身,登记待处理:可调用)->可调用:
        '把一条转发来的审批接到会话待处理交互上'
        上下文=自身.上下文

        def 监听(拥有方:object,请求:dict,下一:可调用)->object:
            '有会话就挂上待决审批，作答或委托后再把结果交回瀑布'
            会话标识=上下文.sessions.scopeOf(拥有方)
            if 会话标识 is None:
                return 下一()
            待=待决审批(会话标识,审批呈现.从请求(请求))
            完成=threading.Event()#域卸下要等本轮 finally

            def 委托清理():
                '域卸下时把未作答的请求交给下一环，并等本轮收尾'
                待.委托()
                完成.wait()

            撤销=登记待处理(待,委托清理)
            try:
                try:
                    return 待.结果
                except 审批委托 as 错误:
                    if 待.是委托(错误):
                        return 下一()
                    raise
            finally:
                撤销()
                完成.set()

        return 监听


default=审批界面插件
