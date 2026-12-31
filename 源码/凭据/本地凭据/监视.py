'凭证文档的文件系统监视，对齐 chokidar 的忽略初扫与写入稳定窗口'
from __future__ import annotations
lazy import os,threading,time
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类

@数据类(frozen=True)
class 监视选项:
    '写入稳定窗口。没给选项时用 100 与 10，来自原先缺席 awaitWriteFinish 的缺省'
    稳定阈值:int
    轮询间隔:int

class 路径监视器:
    '缺席仍跟踪该路径；稳定后发 `all`，启动后发 `ready`'
    def __init__(自身,路径:str,选项:监视选项):
        '用路径与监视选项构造监视器'
        自身.路径=路径
        自身.选项=选项
        自身.稳定阈值=选项.稳定阈值
        自身.轮询间隔=选项.轮询间隔
        自身._回调={'all':[],'ready':[],'error':[]}
        自身._锁=threading.Lock()
        自身._已就绪=False
        自身._停止=threading.Event()
        自身._线程=threading.Thread(target=自身._运行)
        自身._线程.daemon=True#守护线程，不挡住进程退出
        自身._线程.start()

    def on(自身,事件:str,回调:可调用)->路径监视器:
        """登记事件回调。
        若 `ready` 已经发生，立即补发一次"""
        立刻=False
        with 自身._锁:
            自身._回调.setdefault(事件,[]).append(回调)
            if 事件=='ready' and 自身._已就绪:
                立刻=True#锁内不调用回调
        if 立刻:
            回调()
        return 自身

    def close(自身):
        '停止接事件并等待监视线程退出'
        自身._停止.set()
        if 自身._线程.is_alive() and threading.current_thread() is not 自身._线程:#不能 join 自己
            自身._线程.join()

    def _发出(自身,事件:str,*位置参数:object):
        '扇出事件到已登记回调'
        with 自身._锁:
            列表=list(自身._回调.get(事件) or [])
        for 回调 in 列表:
            回调(*位置参数)

    def _快照(自身)->tuple:
        '读取目标的存在性、mtime 与大小；缺席为 missing'
        try:
            信息=os.stat(自身.路径)
            return ('file',信息.st_mtime_ns,信息.st_size)
        except OSError:
            return ('missing',None,None)

    def _运行(自身):
        '轮询目标，写入稳定后发出 `all`'
        #初扫只作基线，对齐 ignoreInitial，不发 all
        上次=自身._快照()
        with 自身._锁:
            自身._已就绪=True
        自身._发出('ready')
        while not 自身._停止.is_set():
            间隔=max(float(自身.轮询间隔),1.0)/1000.0#至少 1ms，再换成秒
            if 自身._停止.wait(间隔):
                break
            try:
                现在=自身._快照()
                if 现在==上次:
                    continue
                观察=现在
                #变化后等到同一快照稳住，期间再变就重计时
                if 自身.稳定阈值>0:
                    稳定开始=time.monotonic()
                    while not 自身._停止.is_set():
                        轮询=max(float(自身.轮询间隔),1.0)/1000.0
                        if 自身._停止.wait(轮询):
                            break
                        又=自身._快照()
                        if 又!=观察:
                            观察=又
                            稳定开始=time.monotonic()
                            continue
                        if (time.monotonic()-稳定开始)*1000>=自身.稳定阈值:
                            break
                #拆除已经发生就不再发布这次变化
                if 自身._停止.is_set():
                    break
                上次=观察
                自身._发出('all','change',自身.路径)
            except Exception as 错误:
                自身._发出('error',错误)

def 监视(路径:str,选项:监视选项|None=None)->路径监视器:
    '监视规范化后的文档路径'
    if 选项 is None:
        选项=监视选项(100,10)
    return 路径监视器(路径,选项)
