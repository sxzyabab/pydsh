'''deviceInfo 服务：按需读当前页面的浏览器描述。

只读不存。谁要就现读一次，调用方自己决定怎么用或怎么存。
'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from .浏览器采集 import 页面设备采集工具
lazy from .类型 import 页面设备描述
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['设备信息服务']


class 设备信息服务(服务):
    '当前页面的浏览器描述。不在页面里时整份都是缺失'
    依赖=[]

    def __init__(自身,上下文:上下文):
        '以 deviceInfo 登记'
        super().__init__(上下文,'deviceInfo')

    def 读客户端信息(自身)->页面设备描述:
        '同步读当前页可用的设备描述'
        return 页面设备采集工具.读页面设备信息()
