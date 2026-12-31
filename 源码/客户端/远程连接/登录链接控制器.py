'内存中的登录链接与剪贴板结果，与二维码邀请独立'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...客户端.样式工具 import 剪贴板工具
lazy from .远程连接控制器 import 变化事件
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from . import 远程连接

__all__=['登录链接控制器','登录链接状态']


@数据类
class 登录链接状态:
    '登录链接与复制提示的一份状态'
    网址:object=None
    阶段:str='loading'
    已复制:bool=False
    提示:object=None
    序号:int=0


class 登录链接控制器:
    '读登录链接并写剪贴板；拆除后忽略迟到结果'
    def __init__(自身,远程:远程连接,取访问地址:可调用,可复制凭据:可调用,上下文:上下文):
        '远程提供 loginUrl；访问地址与是否可复制凭据由部署决定'
        自身.远程=远程
        自身.取访问地址=取访问地址
        自身.可复制凭据=可复制凭据
        自身.上下文=上下文
        自身.状态=登录链接状态()
        自身.活着=True
        自身.读世代=0
        自身.警告世代=0

    def 读快照(自身)->登录链接状态:
        '当前状态。两次变化之间是同一个对象'
        return 自身.状态

    def 加载(自身):
        if not 自身.活着 or not 自身.可复制凭据():
            return
        先前=自身.状态.网址
        世代=自身.读世代
        自身.状态.阶段='loading'
        自身.状态.网址=None
        自身.状态.提示=None
        自身.上下文.广播(变化事件)
        try:
            结果=自身.远程.loginUrl()
        except Exception:
            if 自身.活着 and 自身.读世代==世代:
                自身.状态.阶段='error'
                自身.状态.已复制=False
                自身.上下文.广播(变化事件)
            return
        if not 自身.活着 or 自身.读世代!=世代:
            return
        网址=结果.get('value') if isinstance(结果,dict) and 结果.get('ok') else (结果 if isinstance(结果,str) else None)
        if isinstance(结果,dict) and 结果.get('ok') is False:
            网址=None
        自身.状态.网址=网址
        自身.状态.阶段='ready' if 网址 is not None else 'error'
        if 自身.状态.网址!=先前:
            自身.状态.已复制=False
        自身.上下文.广播(变化事件)

    def 作废(自身):
        '部署地址变了，丢掉旧凭据读'
        自身.读世代+=1
        自身.警告世代+=1
        自身.状态.网址=None
        自身.状态.已复制=False
        自身.状态.提示=None
        自身.状态.阶段='ready'
        自身.上下文.广播(变化事件)

    def 复制(自身):
        if not 自身.活着:
            return
        凭据网址=自身.状态.网址 if 自身.可复制凭据() else None
        网址=凭据网址 or 自身.取访问地址()
        if 网址 is None:
            return
        警告世代=自身.警告世代
        自身.状态.阶段='copying'
        自身.状态.提示=None
        自身.上下文.广播(变化事件)
        try:
            成了=剪贴板工具.写剪贴板(网址)
        except Exception:
            成了=False
        if not 自身.活着:
            return
        自身.状态.阶段='ready'
        if 成了 and 凭据网址 is not None and 自身.状态.网址==网址 and 自身.警告世代==警告世代:
            自身.状态.已复制=True
        自身.状态.提示='linkCopied' if 成了 else 'copyFailed'
        自身.状态.序号=自身.状态.序号+1
        自身.上下文.广播(变化事件)

    def 拆除(自身):
        自身.活着=False
        自身.状态.网址=None
        自身.状态.提示=None
        自身.状态.已复制=False
        自身.上下文.广播(变化事件)
