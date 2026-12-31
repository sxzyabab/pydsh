'把发现登记到插件页，并在 Host 变更时保持最新'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..发现.发现区 import 发现区 as 发现区类
lazy from ..市场.市场存储 import 发现控制
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['插件市场界面插件']


class 插件市场界面插件:
    '把发现登记到插件页，并在 Host 变更时保持最新'
    依赖=['slots','pluginMarket','pluginRegistryProbe','pluginManager']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        # 建发现控制，卸下时拆掉
        上下文=自身.上下文
        def 取基址()->object:
            '图片地址相对服务端的公告根'
            return 上下文.webApp.getAdvertisedUrl()
        控制=发现控制(上下文,取基址)
        def 登记控制()->可调用:
            '卸下时停止发布'
            def 清理():
                '停止发布'
                控制.拆除()
            return 清理
        上下文.副作用(登记控制,'ui-plugin-market: controller')
        # 订阅索引、组合包和重连，卸下时退订
        def 订失效()->可调用:
            '索引源、已安装组合包和重连'
            def 源变(块:object=None):
                '索引源变了'
                控制.源变更()
            def 包变(块:object=None):
                '组合包变了'
                控制.组合包变更()
            def 重置():
                '重连后重读索引源，并丢掉详情'
                控制.源变更()
                控制.详情重置()
            拆除表=[
                上下文.监听('plugin-market/changed',源变),
                上下文.监听('plugin-manager/changed',包变),
                上下文.on('connection/reset',重置),
            ]
            def 退订():
                '退掉全部订阅'
                for 拆 in 拆除表:
                    拆()
            return 退订
        上下文.副作用(订失效,'ui-plugin-market: host invalidations')
        # 把发现页登记到插件标签
        面=控制.面()
        def 标签()->str:
            '标签上的中文'
            return '发现'
        def 注入(*位置参数:object)->dict:
            '发现页拿到控制器的面'
            return 面
        def 挂标签()->object:
            '登记发现标签'
            return 上下文.slots.register({
                'name':'plugins.tab',
                'id':'discover',
                'label':标签,
                'inject':注入,
            },发现区类)
        上下文.slots.inject('plugins.tab',挂标签)

default=插件市场界面插件
