'网页搜索设置插件：命名空间被服务时登记设置页'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import 设置页,表单
lazy from .表单 import 网页搜索表单,注入,刷新凭据,拆表单,网页搜索命名空间
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['设置页','网页搜索设置界面插件']


class 网页搜索设置界面插件:
    'Host 提供 web-search-deepseek 期间，把本页登记进 plugins.item'
    依赖=['slots','credentials','configForms']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        表单=网页搜索表单.新建(上下文.configForms.get(网页搜索命名空间),上下文)

        def 订表单()->可调用:
            '表单与凭据订阅跟着插件走'
            def 拆():
                '释放表单暂存与作用域订阅'
                拆表单(表单)
            return 拆
        上下文.副作用(订表单,'ui-settings-web-search: form subscription')

        def 订凭据()->可调用:
            '凭据引用更新时重读徽章'
            def 引用变了(引用:object):
                '宿主报告本页正在看的引用变了'
                刷新凭据(表单,引用)
            return 上下文.监听('credentials/reference-updated',引用变了)
        上下文.副作用(订凭据,'ui-settings-web-search: credential invalidations')

        def 挂页(已服务:set)->可调用:
            '命名空间被服务时注入插件页'
            def 登记()->object:
                '登记 plugins.item'
                def 标签()->str:
                    '页标题'
                    return '网页搜索'

                def 注入份额(*位置参数:object)->dict:
                    '把这一轮的快照与动作交给设置页'
                    return 注入(表单)
                return 上下文.slots.register({
                    'name':'plugins.item',
                    'id':'web-search',
                    'order':20,
                    'label':标签,
                    'inject':注入份额,
                },设置页.网页搜索设置)
            return 上下文.slots.inject('plugins.item',登记)

        def 监视()->可调用:
            '命名空间出现在镜像里才挂上本页'
            return 上下文.configForms.在已提供期间(
                [网页搜索命名空间],
                挂页,
            )
        上下文.副作用(监视,'ui-settings-web-search: page')

default=网页搜索设置界面插件
