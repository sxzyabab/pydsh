'设置面板上的邀请状态。凭据只留在内存，结算或卸载后丢掉'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import time
lazy from dataclasses import dataclass as 数据类
lazy from threading import Timer as 定时器
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from . import 远程连接

__all__=['远程连接控制器','连接状态','变化事件']

变化事件='remote-connection/changed'


@数据类
class 连接状态:
    '当前邀请轮询的一份状态'
    部署:object=None
    阶段:str='loading'
    邀请票据:object=None
    错误:object=None
    剩余秒:int=0
    保留细节:bool=False


class 远程连接控制器:
    '拥有当前邀请轮询，忽略被顶替的回复'
    def __init__(自身,远程:远程连接,上下文:上下文):
        '远程是宿主的 remoteConnection 服务'
        自身.远程=远程
        自身.上下文=上下文
        自身.状态=连接状态()
        自身.世代=0
        自身.截止=0
        自身.活着=True
        自身.轮询定时=None
        自身.过期定时=None
        自身.在途=set()

    def 读快照(自身)->连接状态:
        '当前状态。两次变化之间是同一个对象'
        return 自身.状态

    def 重连(自身):
        '连接重置后清部署，再读一次'
        自身.状态.部署=None
        自身.上下文.广播(变化事件)
        自身.加载()

    def 加载(自身):
        '刷新部署与保留中的邀请'
        if not 自身.活着 or 自身._忙():
            return
        世代=自身._开始()
        自身.状态.保留细节=自身.状态.阶段=='pending'
        自身.状态.阶段='loading'
        自身.状态.错误=None
        自身.上下文.广播(变化事件)
        def 读这一代():
            '读这一代的状态'
            自身._读取(世代)
        自身._跟踪(读这一代)

    def 创建(自身):
        '换成新邀请'
        部署=自身.状态.部署
        if not 自身.活着 or 自身._忙() or not isinstance(部署,dict) or 部署.get('availability')!='available':
            return
        世代=自身._开始()
        自身.状态.保留细节=自身.状态.阶段=='pending'
        自身.状态.阶段='creating'
        自身.状态.邀请票据=None
        自身.状态.错误=None
        自身.上下文.广播(变化事件)
        def 跑创建():
            '建这一代的邀请'
            自身._跑创建(世代,部署.get('pollIntervalMs') or 1000)
        自身._跟踪(跑创建)

    def 取消(自身):
        '取消保留中的邀请'
        票=自身.状态.邀请票据
        if not 自身.活着 or 自身._忙() or 票 is None:
            return
        世代=自身._开始()
        自身.状态.保留细节=自身.状态.阶段=='pending'
        自身.状态.阶段='cancelling'
        自身.状态.错误=None
        自身.上下文.广播(变化事件)
        def 跑取消():
            '取消这一张票'
            自身._跑取消(世代,票)
        自身._跟踪(跑取消)

    def 拆除(自身):
        '停轮询并丢掉凭据'
        自身.活着=False
        自身._开始()
        自身.状态.邀请票据=None
        自身.状态.保留细节=False
        自身.上下文.广播(变化事件)

    def _忙(自身)->bool:
        return 自身.状态.阶段 in ('creating','cancelling')

    def _开始(自身)->int:
        if 自身.轮询定时 is not None:
            自身.轮询定时.cancel()
            自身.轮询定时=None
        if 自身.过期定时 is not None:
            自身.过期定时.cancel()
            自身.过期定时=None
        自身.世代+=1
        return 自身.世代

    def _当前(自身,世代:int)->bool:
        return 自身.活着 and 世代==自身.世代

    def _跟踪(自身,动作:可调用):
        '动作是无参函数。远端错误由动作自己落成失败态，这里不再兜一层，免得把缺陷也吞掉'
        动作()

    def _失败(自身,世代:int,错误键:str):
        if not 自身._当前(世代):
            return
        自身.状态.阶段='error'
        自身.状态.错误=错误键
        自身.状态.保留细节=False
        自身.上下文.广播(变化事件)

    def _跑创建(自身,世代:int,轮询间隔:int):
        try:
            结果=自身.远程.create()
        except Exception:
            自身._失败(世代,'createFailed')
            return
        if not 自身._当前(世代):
            return
        if isinstance(结果,dict) and 结果.get('ok') is False:
            自身._失败(世代,'createFailed')
            return
        票=结果.get('value') if isinstance(结果,dict) and 'value' in 结果 else 结果
        if not isinstance(票,dict):
            自身._失败(世代,'createFailed')
            return
        自身.截止=time.monotonic()*1000+票.get('lifetimeMs',0)
        自身.状态.邀请票据=票
        自身.状态.阶段='pending'
        自身.状态.剩余秒=自身._剩余秒()
        自身.状态.保留细节=False
        自身.上下文.广播(变化事件)
        自身._安排(世代,轮询间隔)

    def _跑取消(自身,世代:int,票:dict):
        try:
            结果=自身.远程.cancel(票['id'])
        except Exception:
            自身._失败(世代,'cancelFailed')
            return
        if not 自身._当前(世代):
            return
        if isinstance(结果,dict) and 结果.get('ok') is False:
            自身._失败(世代,'cancelFailed')
            return
        状态值=结果.get('value') if isinstance(结果,dict) and 'value' in 结果 else 结果
        自身.状态.邀请票据=None
        自身.状态.阶段='replaced' if 状态值=='none' else 状态值
        自身.状态.保留细节=False
        自身.上下文.广播(变化事件)

    def _读取(自身,世代:int):
        票=自身.状态.邀请票据
        try:
            结果=自身.远程.status(None if 票 is None else 票.get('id'))
        except Exception:
            自身._失败(世代,'loadFailed' if 票 is None else 'statusFailed')
            return
        if not 自身._当前(世代):
            return
        if isinstance(结果,dict) and 结果.get('ok') is False:
            自身._失败(世代,'loadFailed' if 票 is None else 'statusFailed')
            return
        值=结果.get('value') if isinstance(结果,dict) and 'value' in 结果 else 结果
        if not isinstance(值,dict):
            自身._失败(世代,'loadFailed' if 票 is None else 'statusFailed')
            return
        状态=自身.状态
        状态.部署=值
        状态.剩余秒=自身._剩余秒()
        状态.错误=None
        状态.保留细节=False
        if 票 is None:
            状态.阶段='ready'
        elif 值.get('ticket')=='none':
            状态.阶段='replaced'
        else:
            状态.阶段=值.get('ticket')
        if 状态.阶段!='pending' or 值.get('availability')!='available':
            状态.邀请票据=None
        自身.上下文.广播(变化事件)
        if 自身.状态.邀请票据 is None:
            自身._开始()
        else:
            自身._安排(世代,值.get('pollIntervalMs') or 1000)

    def _剩余秒(自身)->int:
        return max(0,int((自身.截止-time.monotonic()*1000+999)//1000))

    def _安排(自身,世代:int,轮询间隔:int):
        剩余=自身.截止-time.monotonic()*1000
        if 剩余<=0:
            自身.状态.邀请票据=None
            自身.状态.阶段='expired'
            自身.状态.剩余秒=0
            自身.状态.保留细节=False
            自身.上下文.广播(变化事件)
            return
        def 到期():
            自身._开始()
            自身.状态.邀请票据=None
            自身.状态.阶段='expired'
            自身.状态.剩余秒=0
            自身.状态.保留细节=False
            自身.上下文.广播(变化事件)
        自身.过期定时=定时器(剩余/1000,到期)
        自身.过期定时.daemon=True
        自身.过期定时.start()
        def 轮询():
            自身.轮询定时=None
            def 读这一代():
                '读这一代的状态'
                自身._读取(世代)
            自身._跟踪(读这一代)
        自身.轮询定时=定时器(min(轮询间隔,剩余)/1000,轮询)
        自身.轮询定时.daemon=True
        自身.轮询定时.start()
