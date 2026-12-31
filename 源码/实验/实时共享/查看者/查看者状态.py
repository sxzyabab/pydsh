'查看页的唯一状态主人：上下文事实、状态事实、推出来的状态与授予档'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import threading
if 仅类型检查:
    from ...依赖.cordis import 上下文
lazy from dataclasses import dataclass as 数据类,field as 字段
lazy from ..查看者能力 import 查看者能力,读查看者能力
__all__=['查看者页面状态','查看者页面存储','读查看者状态','查看者变了']
查看者变了='liveshare/viewer-changed'#查看者页面存储一次写入广播一次

分享结束状态={'share-stopped':'stopped','share-expired':'expired'}


@数据类
class 查看者页面状态:
    '这一页读到的事实与由它推出来的值'
    上下文事实:dict=字段(default_factory=dict)
    状态事实:dict=字段(default_factory=dict)
    状态:str='connecting'
    能力:查看者能力=字段(default_factory=查看者能力)


class 查看者页面存储:
    '这一页状态只从这里写'
    def __init__(自身,上下文:上下文):
        '状态就长在存储上'
        自身.上下文=上下文
        自身.状态=查看者页面状态()
        自身.事实锁=threading.Lock()#两条读取线都会补上下文事实

    def 读快照(自身)->查看者页面状态:
        '当前状态。两次变化之间是同一个对象'
        return 自身.状态

    def 订(自身,监听:可调用)->object:
        '把 liveshare/viewer-changed 转成无参回调，交回退订'
        def 变化(*_忽略:object):
            监听()
        return 自身.上下文.监听(查看者变了,变化)

    def 变了(自身):
        '一次写入广播一次'
        自身.上下文.广播(查看者变了)

    def 发布能力(自身,回答:object):
        '把这一次 context 回答授予的档写进状态'
        自身.状态.能力=读查看者能力(回答)
        自身.变了()

    def 记下上下文事实(自身,事实:object):
        '没提到的字段保持原样'
        if not isinstance(事实,dict) or len(事实)==0:
            return
        with 自身.事实锁:
            下一=dict(自身.状态.上下文事实)
            下一.update(事实)
            自身.状态.上下文事实=下一
        自身.变了()

    def 记下状态事实(自身,事实:object)->str:
        '只盖住这一次读到的事实，其余保持原样，并发布推出来的状态'
        if not isinstance(事实,dict):
            return 自身.状态.状态
        下一=dict(自身.状态.状态事实)
        下一.update(事实)
        自身.状态.状态事实=下一
        自身.状态.状态=读查看者状态(下一)
        自身.变了()
        return 自身.状态.状态


def 读查看者状态(事实:object)->str:
    '分享自己结束优先。没登录是读者的事。断线和读失败都是 offline'
    if not isinstance(事实,dict):
        return 'connecting'
    if 事实.get('notFound') is True:
        return 'invalid'
    原因=事实.get('reason')
    结束=None if 原因 is None else 分享结束状态.get(原因)
    if 结束 is not None:
        return 结束
    if 事实.get('unauthenticated') is True:
        return 'reauthenticate'
    if 事实.get('ownerOnline') is False or 事实.get('feedFailed') is True:
        return 'offline'
    if 事实.get('unreachable') is True:
        return 'unavailable'
    if 事实.get('unconfirmed') is True:
        return 'connecting'
    return 'ready'
