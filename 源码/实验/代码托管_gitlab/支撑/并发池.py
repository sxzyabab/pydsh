'有界并发：同一时刻最多跑固定数量的独立读取'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import threading

__all__=['并发池工具']

class 并发池工具:
    '有上限的独立读取并发'
    @staticmethod
    def 并发执行(项目表:list,上限:int,任务:可调用):
        """对每个项目跑任务，最多上限个同时进行。
        全部结束后若有失败则抛出第一个失败"""
        if 上限<1:
            raise ValueError('forge-gitlab：并发上限必须为正')
        信号量=threading.Semaphore(上限)
        锁=threading.Lock()
        首错=None
        线程表=[]

        def 跑一项(项目:object):
            '持信号量跑一项，记下第一个失败'
            nonlocal 首错
            with 信号量:
                if 首错 is not None:
                    return
                try:
                    任务(项目)
                except Exception as 错误:
                    with 锁:
                        if 首错 is None:
                            首错=错误

        for 项目 in 项目表:
            线程=threading.Thread(target=跑一项,args=(项目,),daemon=True)
            线程表.append(线程)
            线程.start()
        for 线程 in 线程表:
            线程.join()
        if 首错 is not None:
            raise 首错
