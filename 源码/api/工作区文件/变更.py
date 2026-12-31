'按目标监视文件系统，并把 fs/observed 收成 changes 帧'
from __future__ import annotations
lazy import threading
lazy from collections import deque
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .异常 import 远程错误
lazy from ...文件系统.文件系统 import 解析选项
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...文件系统.文件系统 import 存在观察载荷,缺失观察载荷,文件元数据,文件系统目标

__all__=['工作区变更供给']


class 变更跟随者:
    '一代的观察队列。消费方拉取之前，观察停在这里'
    def __init__(自身,释放:可调用):
        '记下摘掉本代的回调，监视拆除函数等初始化之后才有'
        自身._释放=释放
        自身.错误=None
        自身._队列=deque()
        自身._条件=threading.Condition()#队列与关闭
        自身._已关闭=False
        自身._初始化锁=threading.Lock()
        自身._初始化事件=threading.Event()
        自身._拆除监视=None
        自身._关闭完成=None
        自身._关闭错误=None
        自身._读完=threading.Event()

    @property
    def 是否已关闭(自身)->bool:
        '这一代是否已经停止接收失效通知'
        return 自身._已关闭

    def 推入(自身,观察:tuple):
        '未关闭时入队并唤醒。观察是 (目标,) 或 (目标, 观测)'
        with 自身._条件:#与读取互斥
            if 自身._已关闭:
                return
            自身._队列.append(观察)
            自身._条件.notify()

    def 解决初始化(自身,拆除监视:可调用|None):
        '记下监视的关闭函数。重复调用保持第一次的值'
        with 自身._初始化锁:
            if 自身._初始化事件.is_set():
                return
            自身._拆除监视=拆除监视
            自身._初始化事件.set()#放行正在等的关闭

    def 关闭(自身):
        '停止接收，等初始化后卸掉监视并释放。重复调用是空操作'
        with 自身._条件:
            if 自身._关闭完成 is not None:
                return
            自身._已关闭=True
            自身._关闭完成=threading.Event()
            自身._条件.notify()#叫醒正在等的读取

        def 收尾():
            '初始化之后卸监视，再释放这一代。释放失败覆盖卸监视的失败'
            try:
                自身._初始化事件.wait()#等监视结果
                if 自身._拆除监视 is not None:
                    自身._拆除监视()
            except BaseException as 错误:
                自身._关闭错误=错误
            try:
                自身._释放()
            except BaseException as 错误:
                自身._关闭错误=错误
            finally:
                自身._关闭完成.set()

        #初始化已完成就当场卸，否则另开线程，避免堵住调用方
        if 自身._初始化事件.is_set():
            收尾()
            return
        threading.Thread(target=收尾, daemon=True).start()

    def 等待关闭(自身):
        '等到这一代卸完。卸的时候失败则抛出'
        自身.关闭()#还没关就先开始
        自身._关闭完成.wait()
        if 自身._关闭错误 is not None:
            raise 自身._关闭错误

    def 失败(自身,错误:object):
        '记下监视错误。读取继续'
        自身.错误=错误

    def 读取(自身):
        '拉到关闭为止。关闭时还排着的观察随本代丢掉'
        while True:
            with 自身._条件:
                if 自身._已关闭:
                    break
                观察=自身._队列.popleft() if 自身._队列 else None
                if 观察 is None:
                    自身._条件.wait()#等推入或关闭
                    continue
            yield 观察
        if 自身.错误 is not None:
            raise 自身.错误#排空之后才抛


class 工作区变更供给:
    '拥有目标监视、fs/observed 和每一代 changes'
    def __init__(自身,上下文:上下文):
        '订阅观察。拆除时关闭仍然打开的代'
        自身._上下文=上下文
        自身._跟随者集合=set()

        def 观察(目标:文件系统目标,观测:存在观察载荷|缺失观察载荷,*其余:object):
            '把一次 fs/observed 推进每一代'
            for 跟随者 in list(自身._跟随者集合):#快照，避免关闭时改集合
                跟随者.推入((目标,观测))

        def 登记拆除()->可调用:
            '拆除时等各代自己读完'
            def 拆除供给():
                '不拿关闭旗打断正在读的内容'
                for 跟随者 in list(自身._跟随者集合):
                    跟随者._读完.wait()
                自身._跟随者集合.clear()
            return 拆除供给

        上下文.监听('fs/observed',观察)
        上下文.副作用(登记拆除,'workspace-files.changes')#寿命结束时关闭

    def 跟随(自身,工作区根:str,路径:str,信号:object):
        '打开一个目标监视。目录必须落在工作区根里。先产出 ready，再产出当前元数据'

        def 释放():
            '从活着的代里摘掉这一代'
            自身._跟随者集合.discard(跟随者)#幂等

        跟随者=变更跟随者(释放)
        自身._跟随者集合.add(跟随者)#解析期间的观察不丢
        拆除监视=None
        try:
            #根或目标没有解析出来，或中途已关，就不建监视
            根=自身._上下文.fs.解析(工作区根)
            if 根 is None or 跟随者.是否已关闭:
                return
            目标=自身._上下文.fs.解析(路径,解析选项(工作区根))
            if 目标 is None:
                return

            def 状态()->文件元数据|None:
                '读当前元数据。目录落在工作区外则拒绝'
                信息=自身._上下文.fs.状态(目标)
                if 信息 is not None and 信息.类型=='directory' and not 自身._上下文.fs.包含(根,目标):
                    raise 远程错误('workspace-file/outside-workspace','目录在工作区之外',{'path':路径})
                return 信息

            状态()#建监视前先看一次

            def 变更回调(错误:object=None):
                '监视失效。有错误则失败，否则把目标推进队列'
                if 错误 is not None:
                    跟随者.失败(错误)
                    return
                if not 跟随者.是否已关闭:
                    跟随者.推入((目标,))#没有观测的失效

            try:
                拆除监视=自身._上下文.fs.监视(目标,变更回调,None)
                if 跟随者.错误 is not None:#建立期间已经失败
                    raise 跟随者.错误
            except BaseException as 错误:
                失败=跟随者.错误 if 跟随者.错误 is not None else 错误
                raise 远程错误('workspace-file/watch-unsupported',str(失败),{'path':路径})
            跟随者.解决初始化(拆除监视)
            yield {'kind':'ready'}
            for 观察 in 跟随者.读取():
                被观察=观察[0]
                if 被观察.目标键!=目标.目标键:
                    continue
                信息=状态()#失效后再读当前元数据
                绝对路径=自身._上下文.fs.进程路径(目标)
                if 信息 is not None:
                    变更={'absolutePath':绝对路径,'version':信息.版本}
                else:
                    变更={'absolutePath':绝对路径,'absent':True}
                yield {'kind':'change','change':变更}
        finally:
            #还没建成就补空的拆除函数，卸完才放插件拆除
            跟随者.解决初始化(拆除监视)
            try:
                跟随者.等待关闭()
            finally:
                跟随者._读完.set()
