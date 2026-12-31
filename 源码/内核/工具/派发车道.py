'''全仓库唯一的派发车道按到达序开始并提交，会话事件次序因此确定。

四站顺序不在这里重写，车道只安排哪一段在哪条线程。车道里传的三样东西
（待开始件、落定槽、派发完成）都是不可变值，车道线程是唯一改动车道状态的线程。
'''
from __future__ import annotations
lazy import queue
lazy import threading
lazy from collections import deque
lazy from collections.abc import Callable as 可调用
lazy from concurrent.futures import Future,ThreadPoolExecutor
lazy from contextvars import copy_context as 复制上下文
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .执行 import 并发模式
lazy from .执行管线 import 调用状态,准备站,派发站,最终化站,收尾站
if 仅类型检查:
    from .工具运行时 import 工具运行时

__all__=[
    '待开始件','落定槽','派发完成','派发车道',
]

@数据类(frozen=True)
class 待开始件:
    '车道里排队的一条调用。上下文是交件线程捕获的 contextvars 快照'
    序号:int
    执行输入:dict
    模式:并发模式
    结局:Future
    上下文:object

@数据类(frozen=True)
class 落定槽:
    '一条已落定的调用，等按序号提交。状态 为 None 表示开始期就失败了'
    序号:int
    执行输入:dict
    结局:Future
    状态:object=None
    上下文:object=None

@数据类(frozen=True)
class 派发完成:
    '池里的工作线程投回车道的一条完成事件'
    序号:int
    状态:object=None#调用状态，或 None 表示派发本身抛了
    错误:object=None

class 派发车道:
    '按到达序开始并提交。独占要等池空，回调在车道线程'
    def __init__(自身,工具:工具运行时,上限:int,开始回调:可调用|None=None,完成回调:可调用|None=None):
        '建站值与车道线程；池等第一次真正并行派发时才建'
        自身.上限=上限
        自身.开始回调=开始回调#执行输入 → None
        自身.完成回调=完成回调#执行输入, 线值 → None
        自身._准备=准备站(工具)#前段，车道线程跑
        自身._派发=派发站(工具)#中段，池线程跑
        自身._后段=最终化站(工具) >> 收尾站(工具)#后段，车道线程跑
        自身._队列=queue.SimpleQueue()#无界、无任务计数，只需 put/get
        自身._池=None
        自身._待开始=deque()#待开始件，按到达序
        自身._在飞={}#序号 → 待开始件；已开始、尚未落定
        自身._待提交={}#序号 → 落定槽
        自身._独占占用=False
        自身._下一个待提交=0
        自身._下一个序号=0
        自身._失败=None
        自身._停收=False
        自身._线程=threading.Thread(target=自身._车道循环,daemon=True,name='工具车道')
        自身._线程.start()

    def 交件(自身,执行输入:dict,模式:并发模式)->Future:
        '把一条调用交给车道，连同交件线程的 contextvars 快照，返回其结果 Future'
        序号=自身._下一个序号
        自身._下一个序号+=1
        结局=Future()
        自身._队列.put(待开始件(序号,执行输入,模式,结局,复制上下文()))
        return 结局

    def 关闭(自身):
        '不再收件，等手上全部提交完，再抛出第一处失败'
        自身._队列.put(None)
        自身._线程.join()
        if 自身._池 is not None:
            自身._池.shutdown(wait=True)
        失败=自身._失败
        自身._失败=None
        if 失败 is not None:
            raise 失败

    def __enter__(自身)->派发车道:
        '进入车道；退出时自动关闭'
        return 自身

    def __exit__(自身,异常类型:object,异常:object,回溯:object)->bool:
        '关闭车道。已有异常时聚合，不替换原异常'
        if 异常 is None:
            自身.关闭()
            return False
        try:
            自身.关闭()
        except BaseException as 关闭错误:
            raise BaseExceptionGroup('工具车道关闭失败',[异常,关闭错误]) from None
        return False

    def _车道循环(自身):
        '唯一改动车道状态的线程'
        while True:
            自身._提交连续的()
            自身._开始能开始的()
            if 自身._停收 and len(自身._待开始)==0 and len(自身._在飞)==0:
                return
            match 自身._队列.get():
                case None:
                    自身._停收=True
                case 派发完成() as 完成:
                    自身._收完成(完成)
                case 待开始件() as 件:
                    自身._待开始.append(件)

    def _有空位(自身,模式:并发模式)->bool:
        '独占要池空且无人占住；并行要不被独占占着且未达上限'
        if 模式 is 并发模式.独占:
            return len(自身._在飞)==0 and not 自身._独占占用
        return not 自身._独占占用 and len(自身._在飞)<自身.上限

    def _开始能开始的(自身):
        '把队头能开始的都开始掉；空位不足就停下等下一次事件'
        while len(自身._待开始)>0 and 自身._有空位(自身._待开始[0].模式):
            自身._开始一件(自身._待开始.popleft())

    def _开始一件(自身,件:待开始件):
        '在交件线程捕获的上下文里跑前段准备；已落定就直接放槽，否则交给池跑中段'
        def 前段():
            '车道线程内的准备、开始回调与池提交'
            自身._在飞[件.序号]=件
            if 件.模式 is 并发模式.独占:
                自身._独占占用=True
            try:
                if 自身.开始回调 is not None:
                    自身.开始回调(件.执行输入)
                状态=调用状态(件.执行输入) >> 自身._准备
            except Exception as 错误:
                自身._记失败(错误)
                件.结局.set_exception(错误)
                del 自身._在飞[件.序号]
                自身._放槽(落定槽(件.序号,件.执行输入,件.结局,上下文=件.上下文))
                return
            if 状态.结果 is not None:
                del 自身._在飞[件.序号]
                自身._放槽(落定槽(件.序号,件.执行输入,件.结局,状态,件.上下文))
                return
            #每个池任务各自拷贝一份上下文，同一条 Context 不能被多个线程同时进入
            派发上下文=件.上下文.copy()
            完成=自身._取池().submit(派发上下文.run,自身._派发.接收,状态)
            def 回报(完成对象:Future,序号:int=件.序号):
                '池线程只投完成事件，不改车道状态'
                try:
                    自身._队列.put(派发完成(序号,状态=完成对象.result()))
                except Exception as 错误:
                    自身._队列.put(派发完成(序号,错误=错误))
            完成.add_done_callback(回报)
        件.上下文.run(前段)

    def _取池(自身)->ThreadPoolExecutor:
        '第一次真正要并行派发时才建池'
        if 自身._池 is None:
            自身._池=ThreadPoolExecutor(max_workers=自身.上限,thread_name_prefix='工具派发')
        return 自身._池

    def _收完成(自身,项目:派发完成):
        '收一条派发完成：先离开在飞，再按序放槽'
        件=自身._在飞.pop(项目.序号)
        自身._独占占用=False
        if 项目.错误 is not None:
            自身._记失败(项目.错误)
            件.结局.set_exception(项目.错误)
            自身._放槽(落定槽(项目.序号,件.执行输入,件.结局,上下文=件.上下文))
            return
        自身._放槽(落定槽(项目.序号,件.执行输入,件.结局,项目.状态,件.上下文))

    def _放槽(自身,槽:落定槽):
        '记下一条已落定，等按序提交'
        自身._待提交[槽.序号]=槽

    def _提交连续的(自身):
        '把从下一待提交起连续的槽按序提交'
        while 自身._下一个待提交 in 自身._待提交:
            槽=自身._待提交.pop(自身._下一个待提交)
            自身._下一个待提交+=1
            if 槽.状态 is not None:
                自身._提交一件(槽)

    def _提交一件(自身,槽:落定槽):
        '在交件线程捕获的上下文里用后段管线跑最终化与收尾，再交回调用方'
        def 提交():
            '车道线程内的后段与结局落定'
            try:
                线值=槽.状态 >> 自身._后段
                if 自身.完成回调 is not None:
                    自身.完成回调(槽.执行输入,线值)
                槽.结局.set_result(线值)
            except Exception as 错误:
                自身._记失败(错误)
                槽.结局.set_exception(错误)
        槽.上下文.run(提交)

    def _记失败(自身,错误:object):
        '只留第一处失败'
        if 自身._失败 is None:
            自身._失败=错误
