'一个终端所有者的窗口保持与保守空闲回收'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from threading import Event as 事件
lazy import threading
lazy from time import perf_counter as 性能计数
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy from ...工具.线程调度 import 线程调度器
lazy from .异常 import 终端不可用

__all__=['终端保持','终端时钟工具']


class 终端时钟工具:
    '单调时钟毫秒与同步结果直通'
    @staticmethod
    def 现在毫秒()->float:
        '单调时钟的毫秒数，对齐 performance.now'
        return 性能计数()*1000#秒换毫秒

    @staticmethod
    def 等到结果(结果:object)->object:
        '调用方已经直接拿到结果'
        return 结果


class 终端保持:
    '恰好一个所有者编排保持、观察和可重试的进程清理'
    def __init__(自身,策略:dict,检查:可调用,终止:可调用,失败时:可调用):
        '记下时序、观察、终止和失败去向，并立刻排一次检查'
        自身._策略=策略
        自身._检查=检查
        自身._终止=终止
        自身._失败时=失败时
        自身._保持者=set()#物理窗口
        自身._纪元=0#输入使观察作废
        自身._定时器=None
        自身._取消=None
        自身._观察线程=None
        自身._空闲=None#连续空闲的起点
        自身._关闭中=False
        自身._已拆除=False
        自身._清理=None#失败后清空以便重试
        自身._调度(0)

    def 保持(自身):
        '为一条物理远程流交出 retained。这一帧交完就摘掉这一路'
        if 自身._关闭中 or 自身._已拆除:
            raise 终端不可用('终端正在关闭或不可用')
        持有者=object()

        def 放开():
            '摘掉这一路，并恢复空闲调度'
            if 持有者 not in 自身._保持者:
                return
            自身._保持者.discard(持有者)
            自身.作废()
            自身._调度(0)

        自身._保持者.add(持有者)
        自身.作废()
        自身._取消定时器()
        try:
            yield {'type':'retained'}
        finally:#读者停下也要摘掉
            放开()

    def 作废(自身):
        '接受输入前作废尚未完成的空闲观察'
        自身._纪元+=1
        自身._空闲=None

    def 关闭(自身):
        '开始或加入清理。成功后返回。失败则保持身份已关闭并排一次重试'
        进行中的清理=自身._清理
        if 进行中的清理 is not None:
            进行中的清理.wait()
            if 进行中的清理.错误 is not None:
                raise 进行中的清理.错误
            return
        自身._关闭中=True
        自身.作废()
        自身._取消定时器()
        完成=事件()
        完成.错误=None#失败写在这一次
        自身._清理=完成
        try:
            终端时钟工具.等到结果(自身._终止())
        except BaseException as 错误:
            完成.错误=错误
            自身._清理=None
            完成.set()
            自身._调度(自身._策略['cleanupRetryMs'])
            raise
        完成.set()

    def 释放(自身):
        '停掉定时器，并等观察与最后一次清理'
        自身._已拆除=True
        自身._取消定时器()
        观察=自身._观察线程
        try:
            自身.关闭()
        finally:
            if 观察 is not None:
                观察.join()

    def _取消定时器(自身):
        '清掉尚未触发的定时器'
        自身._定时器=None#先摘掉再取消
        取消=自身._取消
        自身._取消=None
        if 取消 is not None:
            取消()

    def _调度(自身,延迟:int|float):
        '到点后观察空闲，或在关闭中重试清理'
        #已拆、已有表、有人持有，或超时为 0，都不排
        if 自身._已拆除 or 自身._定时器 is not None:
            return
        if not 自身._关闭中 and (len(自身._保持者)>0 or 自身._策略['unattendedTimeoutMs']==0):
            return
        到期=终端时钟工具.现在毫秒()+延迟
        等待毫秒=min(延迟,定时器延迟上限毫秒)
        #排期不接受非正延迟，立刻检查改为 1 毫秒
        if 等待毫秒<=0:
            等待毫秒=1
        记号=object()

        def 到点():
            '到点后看还要不要再等，然后观察或重试关闭'
            if 自身._定时器 is not 记号:
                return
            自身._定时器=None
            自身._取消=None
            剩余=到期-终端时钟工具.现在毫秒()
            if 剩余>0:
                自身._调度(剩余)
                return
            #关闭中则重试清理，失败只交给诊断
            if 自身._关闭中:
                try:
                    自身.关闭()
                except BaseException as 错误:
                    自身._失败时(错误)
                return
            自身._观察()

        自身._定时器=记号
        取消=线程调度器.排期(等待毫秒,到点)
        #排期回来时记号已换，说明中途取消了
        if 自身._定时器 is 记号:
            自身._取消=取消
        else:
            取消()

    def _观察(自身):
        '看一次活动。空闲持续到时限就关闭'
        if 自身._观察线程 is not None:
            return
        纪元=自身._纪元

        def 跑():
            '在后台看活动，失败交给诊断'
            try:
                #暂时看不了就当未知，不当成空闲
                try:
                    活动=自身._检查()
                except Exception:
                    活动={'state':'unknown','revision':0}
                if 自身._已拆除 or 自身._关闭中 or len(自身._保持者)>0 or 纪元!=自身._纪元:
                    return
                此刻=终端时钟工具.现在毫秒()
                if 活动['state']!='idle':
                    自身._空闲=None
                    return
                间隔=自身._策略['activityPollIntervalMs']
                空闲=自身._空闲
                #修订变了或中间断了就重新计时
                if 空闲 is None or 空闲['revision']!=活动['revision'] or 此刻-空闲['observedAt']>间隔*2:
                    自身._空闲={'since':此刻,'observedAt':此刻,'revision':活动['revision']}
                else:
                    自身._空闲['observedAt']=此刻
                if 此刻-自身._空闲['since']>=自身._策略['unattendedTimeoutMs']:
                    自身.关闭()
            except BaseException as 错误:
                自身._失败时(错误)
            finally:
                自身._观察线程=None
                if not 自身._关闭中:
                    自身._调度(自身._策略['activityPollIntervalMs'])

        自身._观察线程=threading.Thread(target=跑, daemon=True); 自身._观察线程.start()#释放时要等它
