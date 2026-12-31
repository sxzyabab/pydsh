'一条窗口保持，由这个终端的全部出现共用'
from __future__ import annotations
lazy from threading import Event as 事件
lazy from threading import Thread as 线程
lazy from threading import current_thread as 当前线程#释放时不要等自己
lazy from ....api.终端控制器 import 终端不可用

__all__=['终端窗口保持']


class 终端窗口保持:
    '流上的确认门控每个物理连接的输出附着'
    def __init__(自身,终端调用:object,会话标识:str,标识:str):
        '直接迭代 terminalController.retain 并开始消费'
        自身._等待者=set()#还在等确认的人
        自身._代际=None#当前已确认的保持
        自身._失败=None#终端域失败
        自身._终端调用=终端调用
        自身._会话标识=会话标识
        自身._标识=标识
        自身._消费线程=线程(target=自身._消费,daemon=True)#后台消费
        自身._消费线程.start()

    @property
    def 已失败(自身)->bool:
        '是否因为终端域失败结束，从而允许显式重试'
        return 自身._失败 is not None

    def 就绪(自身,信号:object):
        '在跟随屏幕之前，等待当前物理保持已被确认'
        if 自身._失败 is not None:
            raise 自身._失败
        if 自身._代际 is not None:#这一代已经确认过
            return
        完成=事件()
        完成.错误=None#拒绝时把原因挂在这次等待上

        def 解决():
            '确认到达'
            完成.set()

        def 拒绝(错误:object):
            '取消或失败'
            完成.错误=错误
            完成.set()

        一对=(解决,拒绝)#这一位等待者
        自身._等待者.add(一对)
        try:
            完成.wait()
            if 完成.错误 is not None:
                if isinstance(完成.错误,BaseException):#异常原样抛出
                    raise 完成.错误
                raise RuntimeError(str(完成.错误))#不是异常就收成一条
        finally:#无论成败都摘掉这一位
            自身._等待者.discard(一对)

    def 释放(自身)->object:
        '放开这个窗口的全部确认等待，并等到保留流自己结束。失败返回，不抛'
        try:#拆除失败不带出
            自身._拒绝(RuntimeError('终端窗口保持已释放'))
            线程=自身._消费线程
            if 线程 is not None and 线程 is not 当前线程():#不是自己才等
                线程.join()
        except Exception:
            return None
        return None

    def _消费(自身):
        '第一帧 retained 放开等待者。流失败则全部拒绝'
        try:
            已确认=False#是否见过 retained
            for 帧 in 自身._终端调用.保持窗口(自身._会话标识,自身._标识,None):
                if 帧['type']=='retained':
                    已确认=True
                    自身._代际=True
                    for 解决,拒绝 in list(自身._等待者):
                        解决()
                    自身._等待者.clear()
            if 自身._失败 is None and not 已确认:#没有确认就结束
                自身._拒绝(终端不可用('终端窗口保持已结束'))
        except BaseException as 错误:#流失败
            自身._拒绝(错误)

    def _拒绝(自身,错误:object):
        '记下失败并拒绝全部等待者'
        if isinstance(错误,Exception):#普通异常原样留下
            自身._失败=错误
        else:#KeyboardInterrupt 一类，或不是异常
            自身._失败=RuntimeError('终端窗口保持失败')
            if isinstance(错误,BaseException):
                自身._失败.__cause__=错误
        自身._代际=None#不再算已确认
        for 解决,拒绝 in list(自身._等待者):
            拒绝(错误)
        自身._等待者.clear()
