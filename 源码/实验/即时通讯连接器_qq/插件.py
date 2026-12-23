'QQ 平台插件的入口：把 qq 登记进连接器，直到插件被拆掉'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.schemastery import 字典字段
if 仅类型检查:
    from ...依赖.cordis import 上下文
from .异常 import 即时通讯连接器qq错误
from .平台 import http提交者,qq平台登记,适配器服务名,默认请求超时毫秒

__all__=['即时通讯连接器qq插件']


class 即时通讯连接器qq插件:
    '把 qq 登记进连接器。没有适配器就报这个平台，不拖垮连接器'
    依赖=['imConnector','http']
    Config=字典字段()

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        适配器=上下文.获取服务(适配器服务名,False)
        if 适配器 is None:
            raise 即时通讯连接器qq错误(
                'QQ 平台需要一个已挂载的平台适配器（'+适配器服务名+'）；请加载 QQ 适配器包')
        登记体=qq平台登记(http提交者(默认请求超时毫秒),适配器)
        撤销=上下文.imConnector.登记平台(登记体)

        def 寿命():
            '拆插件时撤掉平台登记，该平台的机器人一起停'
            def 拆除():
                撤销()
            return 拆除
        上下文.副作用(寿命,'imConnector.registerPlatform(qq)')
