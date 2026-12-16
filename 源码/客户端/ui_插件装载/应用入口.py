'插件主栏的导航，以及侧栏和主栏的登记。安装变更由 Host 事件转给控制器'
from dataclasses import dataclass as 数据类,field as 字段
from .呈现 import 取中文文本
from . import 插件刷新浮动提示,插件面板图标,装载页面板
from .装载控制 import 插件装载控制
from .装载存储 import 变化事件

__all__=['命名空间','面板标识','插件装载界面插件','装载状态','装载存储']

命名空间='pluginManager'
面板标识='plugins'


def 初始视图():
    '默认落在已安装列表'
    return {'kind':'list'}


@数据类
class 装载状态:
    '插件主栏的导航'
    视图:dict=字段(default_factory=初始视图)
    标签:str='installed'


class 装载存储:
    '插件主栏导航的写入口。状态长在实例上，变化走 context 广播'
    def __init__(自身,上下文):
        '记下广播用的上下文'
        自身.上下文=上下文
        自身.状态=装载状态()

    def 读快照(自身):
        '当前导航。两次变化之间是同一个对象'
        return 自身.状态

    def 订导航(自身,监听):
        '导航换一份就通知。广播不带载荷，监听直收'
        return 自身.上下文.监听(变化事件,监听)

    def 设视图(自身,视图):
        '切换列表、更多、组合包、官方条目或行'
        自身.状态.视图=视图
        自身.上下文.广播(变化事件)

    def 设标签(自身,标签):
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

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        # 建控制器，卸下时拆掉
        上下文=自身.上下文
        控制=插件装载控制(上下文)
        def 拆除控制():
            '卸下时拆掉控制器'
            def 拆():
                '停止发布'
                控制.拆除()
            return 拆
        上下文.副作用(拆除控制,'ui-plugin-manager: controller')
        # 订阅安装变更、日志和进度，卸下时退订
        def 订失效():
            '订阅安装变更、日志、进度和重连'
            def 刷新(_变化):
                '还没读过则不刷新'
                if 控制.读快照().状态!='idle':
                    控制.加载()
            def 记日志(块):
                '把日志交给控制器'
                控制.追加日志(块)
            def 记进度(进度):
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
        面=控制.注入(取中文文本)
        def 挂刷新提示():
            '离开插件页后仍显示刷新失败'
            def 注入刷新(*位置参数):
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
        装载=装载存储(上下文)
        def 挂主栏():
            '登记主面板，离开时收回列表，并提供打开组合包'
            # 注入面并上导航，子槽都挂在根上
            def 注入面(*位置参数):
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
                    装载.设视图({'kind':'list'})
            拆离开=上下文.监听('layout/changed',离开面板)
            # 交出打开组合包，卸下时拆掉这份导航
            def 打开组合包(包名):
                '选中插件主栏并打开该组合包，不改当前会话'
                上下文.layout.选择主面板(面板标识)
                装载.设标签('installed')
                装载.设视图({'kind':'package','name':包名})
            拆导航=上下文.反射.提供服务('pluginNavigation',{'openBundle':打开组合包})
            yield 拆登记
            yield 拆离开
            def 卸导航():
                '卸掉跨插件导航'
                拆导航()
            yield 卸导航
        上下文.slots.inject('main',挂主栏)
        # 侧栏登记插件入口
        def 面板标签():
            '侧栏上显示的中文'
            return '插件'
        def 挂侧栏():
            '登记侧栏入口'
            return 上下文.slots.register({
                'name':'sidebar.panellist',
                'id':面板标识,
                'order':0,
                'label':面板标签,
            },插件面板图标.插件面板图标)
        上下文.slots.inject('sidebar.panellist',挂侧栏)

default=插件装载界面插件
