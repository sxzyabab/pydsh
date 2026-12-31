'分离运行是一座桥上还没落地的后台钩子。完成是 threading.Event，置位表示该次运行已经结束'
from __future__ import annotations
lazy import threading

class _分离跟踪器:
    '在飞登记；接线方式见模块文档'
    def __init__(自身):
        '创建空登记'
        自身._在飞=set()
        自身._锁=threading.Lock()#登记与排空

    def 登记在飞运行(自身,完成:object):
        '登记一条分离运行直到落地。完成是 threading.Event，置位表示已落地'
        with 自身._锁:
            自身._在飞.add(完成)

    def 标记落地(自身,完成:object):
        '运行结束（成败都算）后置位并清登记'
        完成.set()
        with 自身._锁:
            自身._在飞.discard(完成)

    def 排空在飞运行(自身):
        '等到每条已跟踪运行都落地——包括排空进行中新登记的。阻塞到登记表被观察到为空'
        while True:
            with 自身._锁:
                快照=list(自身._在飞)
            if len(快照)==0:
                return
            for 完成 in 快照:
                完成.wait()
            with 自身._锁:
                for 完成 in 快照:
                    自身._在飞.discard(完成)

分离运行=_分离跟踪器

class 分离运行工具:
    '每个桥一份分离运行跟踪器'
    @staticmethod
    def 创建分离运行()->_分离跟踪器:
        '每个桥的 apply 一份；落地后剔除，避免长会话堆积'
        return _分离跟踪器()
