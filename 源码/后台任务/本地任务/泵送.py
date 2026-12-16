'注册表自有的拉取泵：按有界节拍把任务的输出源拷进环，生产者结算后再抽干一次'
import math,queue,threading
from dataclasses import dataclass

@dataclass
class 守护输出源:
    '注册表包住的输出源。外部规格仍用 read、channel 字典'
    读取:object
    通道:object=None

@dataclass
class 源游标:
    '一个输出源和已经读到的偏移'
    输出源:object
    游标:int

@dataclass
class 泵送汇:
    '泵写进环的两个入口'
    追加:object
    溢出:object

def 启动泵送(源列表,汇,轮询毫秒,直到):
    '按顺序抽干每个源，睡到轮询毫秒或直到置位，再抽最后一次。立刻返回队列。直到是 threading.Event，置位后结束轮询'
    if (isinstance(轮询毫秒,bool) or not isinstance(轮询毫秒,(int,float))
        or not math.isfinite(轮询毫秒) or 轮询毫秒<=0):
        raise ValueError('非法的泵送 pollMs：需要正的有限毫秒数，实际得到 '+repr(轮询毫秒))
    状态列表=[源游标(源,0) for 源 in 源列表]
    完成=queue.Queue()#None 表示抽干结束，异常对象表示抽干失败

    def 抽干():
        '按源顺序读增量并写入汇'
        下标=0
        while 下标<len(状态列表):
            状态=状态列表[下标]
            源=状态.输出源
            读=源.读取(状态.游标)
            通道=源.通道
            状态.游标=读['nextOffset']
            路径=读['spillPath'] if 'spillPath' in 读 else None
            汇.溢出(下标,路径)
            文本=读['text']
            if len(文本)==0:
                下标+=1
                continue
            有损=读['lossy'] if 'lossy' in 读 else False
            if 通道 is None and (not 有损):
                汇.追加(文本)
            else:
                选项={}
                if 通道 is not None:
                    选项['channel']=通道
                if 有损:
                    选项['gapBefore']=True
                汇.追加(文本,选项)
            下标+=1

    def 循环():
        '轮询直到置位再最后抽一次'
        try:
            while not 直到.is_set():
                抽干()
                直到.wait(轮询毫秒/1000.0)
            抽干()
            完成.put(None)
        except BaseException as 错误:
            完成.put(错误)#抽干失败交给调用方抛出

    轮询线程=threading.Thread(target=循环,daemon=True)
    轮询线程.start()
    return 完成

__all__=['守护输出源','启动泵送']
