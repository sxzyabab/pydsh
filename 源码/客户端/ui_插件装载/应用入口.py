'插件主栏的导航，以及侧栏和主栏的登记。安装变更由 Host 事件转给控制器'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类,field as 字段
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .呈现 import 本地化文本
lazy from . import 插件刷新浮动提示,插件面板图标,装载页面板
lazy from .装载控制 import 插件装载控制
lazy from .装载存储 import 变化事件,列表视图,组合包视图,导航视图
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['命名空间','面板标识','插件装载界面插件','装载导航','导航存储']

命名空间='pluginManager'
面板标识='plugins'


@数据类
class 装载导航:
    '插件主栏的导航'
    视图:导航视图=字段(default_factory=列表视图)
    标签:str='installed'


class 导航存储:
    '插件主栏导航的写入口。状态长在实例上，变化走 context 广播'

    def __init__(自身,上下文:上下文):
        '记下广播用的上下文'
        自身.上下文=上下文
        自身.状态=装载导航()

    def 读快照(自身)->装载导航:
        '当前导航。两次变化之间是同一个对象'
        return 自身.状态

    def 订导航(自身,监听:可调用)->可调用:
        '导航换一份就通知。广播不带载荷，监听直收'
        return 自身.上下文.监听(变化事件,监听)

    def 设视图(自身,视图:导航视图):
        '切换列表、更多、组合包、官方条目或行'
        自身.状态.视图=视图
        自身.上下文.广播(变化事件)

    def 设标签(自身,标签:str):
        '切换已安装或贡献的页'
        自身.状态.标签=标签
        自身.上下文.广播(变化事件)


class 插件装载界面插件:
    '贡献侧栏插件入口和主栏装载页，并跟随 Host 的变更'
    依赖=[
        'slots','pluginManager','pluginInventory',
        'pluginRegistryProbe','configForms','layout',
    ]
    可选依赖=['settings']#设置未上线时装载页不给配置表单

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '建控制器、订阅 Host 变更，并登记侧栏入口与主栏装载页'
        上下文=自身.上下文
        控制=插件装载控制(上下文)

        def 拆除控制()->可调用:
            '卸下时拆掉控制器'
            def 拆():
                '停止发布'
                控制.拆除()
            return 拆
        上下文.副作用(拆除控制,'ui-plugin-manager: controller')

        def 订失效()->可调用:
            '订阅安装变更、日志与进度，卸下时退订'
            def 刷新(_变化:object):
                '还没读过则不刷新'
                if 控制.读快照().状态!='idle':
                    控制.加载()
            def 记日志(块:dict):
                '把日志交给控制器'
                控制.追加日志(块)
            def 记进度(进度:dict):
                '把进度交给控制器'
                控制.安装进度(进度)
            拆除表=[
                上下文.监听('plugin-manager/changed',刷新),
                上下文.监听('plugin-manager/install-log',记日志),
                上下文.监听('plugin-manager/install-state',记进度),
            ]
            def 退订():
                '退掉全部订阅'
                for 拆 in 拆除表:
                    拆()
            return 退订
        上下文.副作用(订失效,'ui-plugin-manager: host invalidations')

        # 离开插件页后仍挂刷新失败提示
        面=控制.注入(本地化文本.取)

        def 挂刷新提示()->可调用:
            '离开插件页后仍显示刷新失败'
            def 注入刷新(*位置参数:object)->dict:
                '刷新失败提示只拿控制器与关掉动作'
                return {
                    '控制器':面['控制器'],
                    'dismissNotice':面['dismissNotice'],
                }
            return 上下文.slots.register({
                'name':'shell.overlay',
                'id':'plugin-manager.refresh-toast',
                'inject':注入刷新,
            },插件刷新浮动提示.插件刷新浮动提示)
        上下文.slots.inject('shell.overlay',挂刷新提示)

        # 主栏登记装载页，离开时收回列表
        装载=导航存储(上下文)

        def 挂主栏():
            '登记主面板，离开时收回列表，并提供打开组合包'
            def 注入面(*位置参数:object)->dict:
                '主栏拿到装载面与导航存储'
                return {
                    **面,
                    '装载存储':装载,
                    '设视图':装载.设视图,
                    '设标签':装载.设标签,
                }
            拆登记=上下文.slots.register({
                'name':'main',
                'key':面板标识,
                'inject':注入面,
                'children':{
                    'plugins.add.actions':{'kind':'list','scope':'root'},
                    'plugins.tab':{'kind':'list','scope':'root'},
                    'plugins.item':{'kind':'list','scope':'root'},
                    'plugins.bundle.activation':{'kind':'keyed','scope':'root'},
                    'plugins.bundle.config':{'kind':'keyed','scope':'root'},
                    'plugins.row.config':{'kind':'keyed','scope':'root'},
                    'plugins.detail.actions':{'kind':'list','scope':'root'},
                    'plugins.detail.badge':{'kind':'list','scope':'root'},
                    'plugins.detail.section':{'kind':'list','scope':'root'},
                },
            },装载页面板.插件装载页)
            def 离开面板():
                '活动面板不是插件页则回到列表'
                if 上下文.layout.读活动面板标识()!=面板标识:
                    装载.设视图(列表视图())
            拆离开=上下文.监听('layout/changed',离开面板)

            # 交出打开组合包与打开列表，卸下时拆掉这份导航
            def 打开组合包(包名:str):
                '选中插件主栏并打开该组合包，不改当前会话'
                上下文.layout.选择主面板(面板标识)
                装载.设标签('installed')
                装载.设视图(组合包视图(名称=包名))
            def 打开列表():
                '选中插件主栏并回到列表'
                上下文.layout.选择主面板(面板标识)
                装载.设标签('installed')
                装载.设视图(列表视图())
            拆导航=上下文.反射.提供服务('pluginNavigation',{
                'openBundle':打开组合包,
                'openList':打开列表,
            })
            yield 拆登记
            yield 拆离开
            def 卸导航():
                '卸掉跨插件导航'
                拆导航()
            yield 卸导航
        上下文.slots.inject('main',挂主栏)

        # 侧栏登记插件入口
        def 面板标签()->str:
            '侧栏上显示的中文'
            return '插件'
        def 挂侧栏()->可调用:
            '登记侧栏入口'
            return 上下文.slots.register({
                'name':'sidebar.panellist',
                'id':面板标识,
                'order':0,
                'label':面板标签,
            },插件面板图标.插件面板图标)
        上下文.slots.inject('sidebar.panellist',挂侧栏)

default=插件装载界面插件
