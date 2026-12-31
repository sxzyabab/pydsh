'注册表自有的拉取泵：按有界节拍把任务的输出源拷进环，生产者结算后再抽干一次'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import math,queue,threading
lazy from .环 import 追加选项
lazy from ...子进程.子进程 import 一次读取

class 守护输出源:
    '注册表包住的输出源。外部规格仍用 read、channel 字典'
    def __init__(自身,读取:可调用,通道:str|None=None):
        '记下读取回调与通道名'
        自身.读取=读取
        自身.通道=通道

class 源游标:
    '一个输出源和已经读到的偏移'
    def __init__(自身,输出源:守护输出源):
        '从偏移 0 开始'
        自身.输出源=输出源
        自身.游标=0

class 泵送汇:
    '泵写进环的两个入口'
    def __init__(自身,追加:可调用,溢出:可调用):
        '两个入口都是回调，由注册表提供'
        自身.追加=追加
        自身.溢出=溢出

class 泵送器:
    '按顺序抽干每个源，睡到轮询毫秒或直到置位，再抽最后一次'
    @classmethod
    def 启动(类,源列表:list,汇:泵送汇,轮询毫秒:int|float,直到:object)->object:
        '校验节拍后起轮询线程。立刻返回队列，调用方 get：抽干结束得到 None，抽干失败得到异常对象并应抛出'
        泵=类(源列表,汇,轮询毫秒,直到)
        泵.开跑()
        return 泵.完成

    def __init__(自身,源列表:list,汇:泵送汇,轮询毫秒:int|float,直到:object):
        '校验轮询节拍并备好每个源的游标'
        if (isinstance(轮询毫秒,bool) or not isinstance(轮询毫秒,(int,float))
            or not math.isfinite(轮询毫秒) or 轮询毫秒<=0):
            raise ValueError('非法的泵送 pollMs：需要正的有限毫秒数，实际得到 '+repr(轮询毫秒))
        自身.状态列表=[源游标(源) for 源 in 源列表]
        自身.汇=汇
        自身.轮询毫秒=轮询毫秒
        自身.直到=直到
        自身.完成=queue.Queue()#None 表示抽干结束，异常对象表示抽干失败

    def 开跑(自身):
        '起一条守护线程跑轮询'
        threading.Thread(target=自身.循环,daemon=True).start()

    def 抽干(自身):
        '按源顺序读增量并写入汇'
        下标=0
        while 下标<len(自身.状态列表):
            状态=自身.状态列表[下标]
            源=状态.输出源
            读=源.读取(状态.游标)
            通道=源.通道
            状态.游标=读.下一偏移
            自身.汇.溢出(下标,读.溢出路径)
            文本=读.文本
            if len(文本)==0:
                下标+=1
                continue
            有损=读.有损
            if 通道 is None and (not 有损):
                自身.汇.追加(文本,追加选项())
            else:
                自身.汇.追加(文本,追加选项(通道=通道,缺口在前=有损))
            下标+=1

    def 循环(自身):
        '轮询直到置位再最后抽一次'
        try:
            while not 自身.直到.is_set():
                自身.抽干()
                自身.直到.wait(自身.轮询毫秒/1000.0)
            自身.抽干()
            自身.完成.put(None)
        except BaseException as 错误:
            自身.完成.put(错误)#抽干失败交给调用方抛出

__all__=['守护输出源','泵送器']

