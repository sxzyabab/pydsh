'两条观察生成器共用的唤醒旗，以及把一阵提交收成一帧的睡眠'
from __future__ import annotations
lazy import threading,time

__all__=['输出等待者','休眠工具']

class 输出等待者:
    '等待之间到达的唤醒不会丢掉'
    def __init__(自身):
        '还没有未消化的唤醒'
        自身._脏=False
        自身._事件=threading.Event()

    def 唤醒(自身):
        '记下一次唤醒；有人正在等就放开'
        自身._脏=True#先立旗，避免放开后丢掉
        自身._事件.set()

    def 等待(自身):
        '下一唤醒或已经到达的唤醒时返回'
        if 自身._脏:
            自身._脏=False
            自身._事件.clear()
            return
        while not 自身._脏:
            自身._事件.wait(0.05)
        自身._脏=False
        自身._事件.clear()

class 休眠工具:
    '观察流合并窗口的睡眠'
    @staticmethod
    def 休眠(毫秒:int,信号:object=None):
        '睡过合并窗口'
        time.sleep(毫秒/1000.0)
