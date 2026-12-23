'桌面登录桥报告有没有配置过模型密钥'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from .异常 import 账号设置错误
from ..ui_入口 import 发起页
if 仅类型检查:
    from ..ui_入口 import 页面

__all__=['读上手引导密钥','记下页面','登记补做']

补登记=None#等页面到达后要补做的登记
已到页面=False#至少有一页到达过
已补登记=False#补做只跑一次
最后一页=None#最近到达的页，供迟到的登记补做


def 记下页面(页面:页面|None):
    '页面装备钩子把这一页交进来。要等页面才有的登记在这时做'
    global 已到页面,已补登记,最后一页
    if 页面 is None:
        raise 账号设置错误('账号界面没有页面')
    已到页面=True
    最后一页=页面
    if 补登记 is not None and 已补登记 is False:
        已补登记=True
        补登记(页面.窗口)


def 登记补做(函数:可调用):
    '登记界面把桌面和原生平台的登记交到这里。页面到了就立刻补做'
    global 补登记,已补登记
    补登记=函数
    if 已到页面 and 已补登记 is False:
        已补登记=True
        函数(最后一页.窗口)


def 读上手引导密钥()->object:
    '读和原生登录同一份安全事实。没有桌面桥就失败'
    页=发起页()
    if 页 is None:
        raise 账号设置错误('账号界面还没有发起的页面')
    桥=getattr(页.窗口,'dshOnboarding',None)
    if 桥 is None:
        raise RuntimeError('桌面登录桥不可用')
    return 桥.hasApiKey()
