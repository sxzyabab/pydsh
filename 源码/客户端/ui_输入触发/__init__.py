'输入触发。内核归约与浏览器菜单视图分两处，入口在 服务'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import (
    异常,
    类型,
    内核,
    槽,
    服务约定,
    菜单状态,
    控制器,
    候选与点选,
    服务,
    菜单视图,
    样式_菜单视图,
)
lazy from .服务 import 触发服务
lazy from .菜单视图 import 菜单视图 as 菜单视图组件
lazy from .异常 import 输入触发错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '输入触发界面插件','异常','类型','内核','槽','服务约定','控制器','服务','菜单视图',
    '样式_菜单视图',
]


class 输入触发界面插件:
    '挂上触发服务，再把菜单视图放进输入叠层'
    依赖=['sessions']#控制器按会话作用域解析

    def __init__(自身,上下文:上下文,配置值:object=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        上下文.启动插件(触发服务)

        #槽位、触发服务和会话都在之后，菜单才挂进输入叠层
        def 叠层就绪(作用域:上下文,配置:object=None):
            '槽位、触发服务和会话都在之后登记菜单'
            会话=作用域.获取服务('sessions')

            def 登记菜单()->object:
                '按会话解析这一场菜单的注入'

                def 注入面(会话标识:str,*位置参数:object)->dict:
                    '没有作用域就抛出。有则交出这场会话的控制器份额'
                    作用=会话.scope(会话标识)
                    if 作用 is None:
                        raise 输入触发错误('ui-input-trigger: session "'+str(会话标识)+'" resolved no scope')
                    控制器=作用域.inputTriggers.sessionOf(作用)

                    def 处理选择(来源:str,下标:int,动作:str='pick'):
                        '点选候选，或按候选的下钻动作落定'
                        控制器.pick(来源,下标,动作)

                    def 悬停(来源:str,下标:int):
                        '指针和键盘共用一处高亮'
                        控制器.hover(来源,下标)

                    def 按下屑(来源:str,下标:int):
                        '面包屑走下钻'
                        控制器.pickCrumb(来源,下标)

                    return {
                        '控制器':控制器,
                        'onPick':处理选择,
                        'onHover':悬停,
                        'onCrumb':按下屑,
                    }
                return 作用域.slots.register({
                    'name':'conversation.input.overlay',
                    'id':'slash-menu',
                    'order':0,
                    'inject':注入面,
                },菜单视图组件)
            作用域.slots.inject('conversation.input.overlay',登记菜单)
        上下文.依赖启动(['slots','inputTriggers','sessions'],叠层就绪)

default=输入触发界面插件
