'按 Lead 串行化的 Team 事务，以及已提交 Team 事件的发布'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import threading
lazy from ..异常 import 团队状态损坏,团队写入未确认
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['团队日志']

class 团队日志:
    '拥有按 Lead 的事务顺序与已提交 Team 事件的发布'
    def __init__(自身,上下文:上下文,投影句柄:可调用):
        '记下上下文与 Team 投影状态读取器'
        自身.ctx=上下文
        自身._投影=投影句柄
        自身._门={}
        自身._门锁=threading.Lock()

    def 状态(自身,领队:object)->dict:
        '''读取一个精确在线 Lead 的权威 Team 状态。

        投影记录被拒绝时抛 团队状态损坏，任务停在最后一次有效状态'''
        投影=自身._投影(领队.session)
        if 'failure' in 投影:
            raise 团队状态损坏(投影['failure'])
        return 投影

    def 事务(自身,根标识:str,操作:可调用)->object:
        '串行化一个 Lead 的变更操作。操作在调用线程执行并返回其结果'
        with 自身._门锁:
            门=自身._门.get(根标识)
            if 门 is None:
                门=threading.Lock()
                自身._门[根标识]=门
        with 门:
            return 操作()

    def 追加并刷新(自身,领队:object,类型:str,数据:dict,任务标识:str):
        '''追加并 checkpoint 一条根拥有的 Team 事件，失败直接抛出。

        追加成功后刷盘失败或没有耐久监听器参与时抛 团队写入未确认：
        记录已可见但耐久性未知，调用方必须先读回再决定是否重试'''
        领队.session.追加(类型,数据)
        try:
            参与=自身.ctx.sessions.落盘(领队.session)
            if 参与 is not True:
                raise RuntimeError('没有会话耐久监听器参与')
        except Exception as 错误:
            raise 团队写入未确认(
                f'任务 {任务标识!r} 已可见，但持久化未确认；重试前请先读回这条任务'
            ) from 错误
