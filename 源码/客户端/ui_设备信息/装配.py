'''设备信息界面的入口：提供 deviceInfo，并把设备卡登记进设置的通用区。

宿主那一半是设备中心。这里只读它的目录，不另存一份，也不为浏览器再养一棵树。
读页面信息不依赖槽位，所以 deviceInfo 先起；槽位到位后再挂卡片。
'''
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from .服务 import 设备信息服务
from .设备信息卡 import 设备信息卡
from .浏览器采集 import 读页面设备信息
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['设备信息界面插件','登记设备卡']


def 登记设备卡(上下文:上下文):
    '把设备卡挂到设置的通用区。目录服务缺席时卡片自己说明读不到'

    def 注入设备卡(_会话标识:object=None,_渲染会话:object=None,窗口:object=None)->dict:
        '份额给这一页的描述快照与宿主目录服务。目录服务缺席时为 None'
        目录服务=上下文.获取服务('deviceHub',False)
        return {'目录':目录服务,'本页':读页面设备信息(窗口)}

    def 登记()->object:
        '登记这一行'
        return 上下文.slots.register({
            'name':'settings.general.item',
            'id':'device-info',
            'order':20,
            'inject':注入设备卡,
        },设备信息卡)
    上下文.slots.inject('settings.general.item',登记)


class 设备信息界面插件:
    '提供 deviceInfo，槽位到位后把设备信息卡登记进设置'
    依赖=[]

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '先起服务，等槽位服务就绪再挂卡片'
        上下文=自身.上下文
        设备信息服务(上下文)

        def 挂卡片(子上下文:上下文):
            '槽位服务在这一层可见之后才登记'
            登记设备卡(子上下文)
        上下文.依赖启动(['slots'],挂卡片)


default=设备信息界面插件
