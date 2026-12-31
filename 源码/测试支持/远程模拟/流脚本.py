from __future__ import annotations
lazy import threading
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .异常 import 远程模拟错误
if 仅类型检查:
    from .调用日志 import 流记录

流结束哨兵=sentinel('流结束哨兵')

class 远程模拟错误工具:
    '把抛出值收成可再抛的异常'

    @staticmethod
    def 转错误(原因:object)->BaseException:
        '抛出值所代表的错误：本身已是异常则原样，否则用其字符串形式新建'
        if isinstance(原因,BaseException):
            return 原因
        return 远程模拟错误(str(原因))

转错误=远程模拟错误工具.转错误

def 帧脚本(项表:object)->可调用:
    '吐完给定项后结束的脚本'
    def 脚本(_参数:object,流:模拟流):
        '推入全部项并结束'
        for 项 in 项表:
            流.推入(项)
        流.结束()
    return 脚本

def 打开流脚本(初始:object=None)->可调用:
    '吐完初始项后保持打开，供活流继续推'
    if 初始 is None:
        初始=()
    def 脚本(_参数:object,流:模拟流):
        '推入初始项'
        for 项 in 初始:
            流.推入(项)
    return 脚本

class 模拟流:
    '一条打开的流：脚本推入队列、单一消费方读取；日志条目跟踪其状态'

    def __init__(自身,记录:流记录,源信号:object):
        '挂上日志条目与打开方取消信号'
        自身.记录=记录
        自身._源信号=源信号
        自身._队列=[]
        自身._已定局=None
        自身._等待=False#唯一读取是否已占住
        自身._排空等待表=[]
        自身._锁=threading.Lock()
        自身._取消器=threading.Event()#本流完成闩
        自身.信号=自身._取消器

    @property
    def 排队数(自身)->int:
        '已推入但消费方尚未拉取的项数'
        return len(自身._队列)

    def 推入(自身,项:object):
        '为消费方排队一项'
        with 自身._锁:
            if 自身.记录.状态!='open':
                return
            自身.记录.已推数+=1
            if 自身._等待:#同步读取已经抛错离开
                自身._等待=False
                return
            自身._队列.append(项)

    def 结束(自身):
        '排队项排空后结束该流'
        自身._定局(('end',), 'ended')

    def 失败(自身,错误:object):
        '排队项排空后，让消费方的下一次读取以错误失败'
        自身._定局(('fail',错误),'failed')

    def 执行脚本(自身,脚本:可调用,参数:object):
        '在本流上启动脚本；同步抛错则流失败'
        try:
            脚本(参数,自身)
        except BaseException as 错误:
            自身.失败(远程模拟错误工具.转错误(错误))

    def _排空闩(自身)->object:
        '已排空则给出已置位的闩，否则登记未置位的闩'
        闩=threading.Event()
        with 自身._锁:
            if 自身._已排空():
                闩.set()
                return 闩
            自身._排空等待表.append(闩)
        return 闩

    def 等到排空(自身):
        '消费方已拉完迄今排队项并等待下一项，或流已不再打开且无未拉项'
        自身._排空闩().wait()

    def __iter__(自身)->模拟流:
        '同步迭代器'
        return 自身

    def __next__(自身)->object:
        '拉取下一项；结束或取消则停止迭代。没有下一项时抛错，不在这里阻塞'
        try:
            值=自身._拉取()
        finally:
            自身._唤醒排空()
        if 值 is 流结束哨兵:
            raise StopIteration
        return 值

    def close(自身):
        '消费方提前离开则取消'
        自身._取消()

    def _拉取(自身)->object:
        '从队列取下一项。没有下一项时占住唯一读取并抛错，调用线程不阻塞'
        with 自身._锁:
            if len(自身._队列)>0:
                return 自身._队列.pop(0)
            if 自身._已定局 is not None:
                return 自身._收尾(自身._已定局)
            if 自身.记录.状态=='cancelled':
                return 流结束哨兵
            if 自身._等待:
                raise 远程模拟错误(f'remote-mock：{自身.记录.端点} 流只能有一个消费者')
            自身._等待=True
            raise 远程模拟错误('remote-mock: 下一项尚未到达')

    def _收尾(自身,定局:tuple)->object:
        '按定局返回哨兵或抛错'
        if 定局[0]=='end':
            return 流结束哨兵
        raise 定局[1]

    def _定局(自身,定局:tuple,状态:str):
        '打开中的流定局为结束或失败'
        with 自身._锁:
            if 自身.记录.状态!='open':
                return
            自身.记录.状态=状态
            自身._已定局=定局
            自身._等待=False
        自身._唤醒排空()

    def _取消(自身,原因:object=None):
        '取消打开中的流，并丢掉未拉项'
        with 自身._锁:
            if 自身.记录.状态=='open':
                自身.记录.状态='cancelled'
                自身._等待=False
                自身._队列[:]=[]
                自身._取消器.原因=原因#留给等中止的一方
                自身._取消器.set()
            自身._队列[:]=[]
        自身._唤醒排空()

    def _已排空(自身)->bool:
        '空队列且在等下一项或已不定打开'
        return len(自身._队列)==0 and (自身._等待 or 自身.记录.状态!='open')

    def _唤醒排空(自身):
        '已排空则兑现全部排空等待'
        with 自身._锁:
            if not 自身._已排空():
                return
            等待表=自身._排空等待表
            自身._排空等待表=[]
        for 闩 in 等待表:
            闩.set()
