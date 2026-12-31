'一代阅读跟随的帧队列。推入或关闭会唤醒正在读的一方'
from __future__ import annotations
lazy import threading
lazy from collections import deque

__all__=['阅读跟随者']

class 阅读跟随者:
    '只收 changed 帧。关闭时丢掉还没读的帧，下一代替基线'
    def __init__(自身):
        '建立空缓冲'
        自身.帧=deque()
        自身.条件=threading.Condition()
        自身.已关闭=False
        自身.失败=None

    def 推入(自身,帧:dict):
        '缓冲一帧并唤醒。已经关闭的代不再接收'
        with 自身.条件:
            if 自身.已关闭:
                return
            自身.帧.append(帧)
            自身.条件.notify_all()

    def 关闭(自身,失败:object|None=None):
        '结束这一代。第一次的失败留下，后面的关闭不再覆盖'
        with 自身.条件:
            if 自身.已关闭:
                return
            if 失败 is not None:
                自身.失败=失败
            自身.已关闭=True
            自身.条件.notify_all()

    def 读取(自身):
        '交出已有的 changed 帧，直到关闭。有失败就在结束后抛出'
        while True:
            with 自身.条件:
                if 自身.已关闭:
                    break
                while len(自身.帧)==0 and 自身.已关闭 is not True:
                    自身.条件.wait()
                if 自身.已关闭:
                    break
                帧=自身.帧.popleft()
            yield 帧
        if 自身.失败 is not None:
            raise 自身.失败
