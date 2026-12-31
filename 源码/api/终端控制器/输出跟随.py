'一条远程流代际的有界输出队列'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from threading import Condition as 条件变量
lazy from threading import RLock as 可重入锁
lazy from collections import deque
lazy from ...基础设施.通用工具 import 紧凑json编码,utf8字节数,重载运算符

__all__=['终端跟随']

@数据类(frozen=True)
class 跟随帧:
    '队列里的一帧。字节是入队时算好的，出队时扣回'
    输出帧:object
    字节:int

class 终端跟随:
    '过慢的跟随者明确失败。稍后附着从屏幕恢复'
    def __init__(自身,最大字节:int):
        '记下这一路跟随者的排队上限'
        自身._最大字节=最大字节
        自身._队列=deque()
        自身._条件=条件变量(可重入锁())#推入里会再拿这把锁
        自身._字节=0
        自身._已关=False
        自身._已结束=False#最后一帧已入队
        自身._失败=None#交给读者的错误

    @property
    def 仍活动(自身)->bool:
        '这条附着是否还接受输入和输出'
        开着=not 自身._已关
        未完=not 自身._已结束
        return 开着 and 未完

    @重载运算符('<<')
    def 推入(自身,帧:dict):
        '排队一帧。超过字节上限则让这一路失败'
        with 自身._条件:
            if 自身._已关 or 自身._已结束:
                return
            字节=utf8字节数(紧凑json编码(帧))
            if 自身._字节+字节>自身._最大字节:
                自身.失败(RuntimeError('终端输出消费者超出缓冲；请重新连接以恢复当前屏幕'))
                return
            自身._队列.append(跟随帧(帧,字节))
            自身._字节+=字节
            自身._条件.notify_all()

    def 失败(自身,错误:BaseException):
        '这条附着失败，终端本身不停。结束后的失败忽略'
        with 自身._条件:
            if 自身._已关 or 自身._已结束:
                return
            自身._失败=错误
            自身._已关=True
            自身._队列.clear()
            自身._字节=0
            自身._条件.notify_all()

    def 完结(自身):
        '交完已排队的帧再结束，包括最后的退出状态'
        with 自身._条件:
            自身._已结束=True
            自身._条件.notify_all()

    def 关闭(自身):
        '停掉这一路跟随，不停终端'
        with 自身._条件:
            自身._已关=True
            自身._队列.clear()
            自身._字节=0
            自身._条件.notify_all()

    def 读取(自身):
        '排出有序帧，直到拆开或失败'
        try:
            while not 自身._已关:
                with 自身._条件:
                    while len(自身._队列)==0 and not 自身._已关 and not 自身._已结束:
                        自身._条件.wait()#等推入、结束或关闭
                    if 自身._已关:
                        break
                    if len(自身._队列)==0 and 自身._已结束:
                        break
                    下一项=自身._队列.popleft()
                    自身._字节-=下一项.字节
                yield 下一项.输出帧
            if 自身._失败 is not None:
                raise 自身._失败
        finally:#无论读者是否走完
            自身.关闭()
