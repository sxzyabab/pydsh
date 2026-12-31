'浏览器登记模组条带：Remote 流放进存储，停靠条目负责按下'
from __future__ import annotations
lazy import threading#观看流在线程里读，不挡住登记
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import 条带 as 条带模块
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..claude代码_模组 import 表面快照

__all__=['智能体工具']

线程类=threading.Thread
锁类=threading.Lock


class 条带存储:
    '这一会话的画面快照。变化走 context 广播'
    def __init__(自身,上下文:上下文,会话号:str):
        '从空画面开始。事实名对全部会话是同一个，会话号进载荷'
        自身.上下文=上下文
        自身.会话号=会话号
        自身.快照=None
        自身.锁=锁类()#观看线程和页面都会碰

    def 设置(自身,下一个:表面快照):
        '替换画面并广播'
        with 自身.锁:#和读互斥
            自身.快照=下一个
        自身.上下文.广播(条带模块.条带变了,自身.会话号)

    def 读快照(自身)->表面快照|None:
        '当前画面。两次变化之间是同一个对象'
        with 自身.锁:#和设置互斥
            return 自身.快照


class 智能体工具:
    '把会话号解析成这一棵树上的智能体'

    @staticmethod
    def 获取智能体(上下文:上下文,会话号:str)->object:
        '把会话号解析成这一棵树上的智能体'
        结果=上下文.sessionController.解析智能体(会话号)
        if isinstance(结果,dict) and 'agent' in 结果:#活的或恢复后的
            return 结果['agent']
        if isinstance(结果,dict) and 'error' in 结果:#拒绝
            raise 结果['error']
        raise RuntimeError('claude-code-mods band: session '+str(会话号)+' has no agent')
