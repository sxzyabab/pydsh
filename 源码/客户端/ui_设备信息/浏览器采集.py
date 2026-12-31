'''页面上的设备描述：同步读一页的 User-Agent 与浏览器特性。

读哪一页由调用方给窗口；没有给窗口时才按发起页找。找不到页面时按「没有浏览器
接口」处理，交回一份只带缺失原因的描述，而不是抛错——调用方只想知道能读到什么。
'''
from __future__ import annotations
lazy from ..ui_入口 import 发起页
lazy from ...宿主.设备中心 import 读浏览器用户代理,用户代理描述
lazy from .类型 import 页面设备描述

__all__=['页面设备采集工具']


class 页面设备采集工具:
    '当前页浏览器描述的读取'

    @staticmethod
    def 读页面设备信息(窗口:object=None)->页面设备描述:
        '同步读这一页可用的设备描述。不在页面里时整份都是缺失'
        if 窗口 is None:
            页=发起页()
            窗口=None if 页 is None else 页.窗口
        环境=None if 窗口 is None else 窗口.navigator
        if 环境 == None:
            return 页面设备描述(无接口=True)
        用户代理=环境.userAgent
        if not isinstance(用户代理,str):
            用户代理=''
        描述=读浏览器用户代理(用户代理)
        平台=描述.平台
        形态=描述.形态
        系统版本=描述.系统版本
        平板=False
        if 环境.platform=='MacIntel':
            触点数=环境.maxTouchPoints
            if not (isinstance(触点数,bool) or not isinstance(触点数,(int,float)) or 触点数<=1):
                if 描述.平台=='macOS':
                    独立=环境.standalone
                    平板=isinstance(独立,bool)
        if 平板 is True:
            平台='iOS'
            形态='tablet'
            系统版本=None
        return 页面设备描述(
            平台,描述.浏览器名,描述.浏览器版本,系统版本,形态,描述.型号,False,
        )