'''页面上的设备描述：同步读一页的 User-Agent 与浏览器特性。

读哪一页由调用方给窗口；没有给窗口时才按发起页找。找不到页面时按「没有浏览器
接口」处理，交回一份只带缺失原因的描述，而不是抛错——调用方只想知道能读到什么。
'''
from __future__ import annotations
from ..ui_入口 import 发起页
from ...宿主.设备中心 import 读浏览器用户代理,用户代理描述
from .类型 import 页面设备描述

__all__=['读页面设备信息']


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
    平板=_是桌面模式平板(环境,描述)
    if 平板 is True:
        平台='iOS'
        形态='tablet'
        系统版本=None
    return 页面设备描述(
        平台,描述.浏览器名,描述.浏览器版本,系统版本,形态,描述.型号,False,
    )


def _是桌面模式平板(环境:object,描述:用户代理描述)->bool:
    '桌面版 UA 的 iPad：平台写成 MacIntel、多点触控、且页面有 standalone'
    if 环境.platform!='MacIntel':
        return False
    触点数=环境.maxTouchPoints
    if isinstance(触点数,bool) or not isinstance(触点数,(int,float)) or 触点数<=1:
        return False
    if 描述.平台!='macOS':
        return False
    独立=环境.standalone
    return isinstance(独立,bool)
