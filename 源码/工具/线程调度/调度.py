'按线程分配模型登记线程，并用唯一的 D3 线程跑定时堆'
import heapq,math,threading,time
from dataclasses import dataclass as 数据类
from .异常 import 线程调度错误

线程类=threading.Thread
条件类=threading.Condition
互斥锁类=threading.Lock
单调时钟=time.monotonic
入堆=heapq.heappush
出堆=heapq.heappop
有限=math.isfinite

允许编号={'D1','D2','D3','D4'}
默认等待毫秒=5000
定时错误上限=128#够定位问题，又不让长跑进程攒住
线程登记={'D1':[],'D2':[],'D3':[],'D4':[]}
定时堆=[]
在堆序号=set()
下个序号=0
定时错误=[]
堆条件=条件类()
D3线程=None
D3启动锁=互斥锁类()
已关闭=False

@数据类(frozen=True)
class 线程登记项:
    '一条已登记线程的凭据。拆除路径必须持有它才有权等待；裸线程拿不到这个凭据'
    编号:str
    名字:str
    线程:object

    def 等待(自身,超时毫秒=None):
        '等待线程结束。给上限且到点仍存活就抛错，不把超时当成已停止'
        自身.线程.join(None if 超时毫秒 is None else 超时毫秒/1000.0)
        if 自身.线程.is_alive():
            raise 线程调度错误(f'{自身.编号} 线程 {自身.名字} 在等待上限内没有结束')


def 启动线程(编号,目标,名字):
    '按线程分配模型建一条线程。编号只接受 D1 到 D4，其余抛错'
    if 编号 not in 允许编号:
        raise 线程调度错误(f'线程编号必须是 D1 到 D4，收到 {编号}')
    if 已关闭:
        raise 线程调度错误('调度器已关闭，不能再启动线程')
    线程=线程类(target=目标,name=名字,daemon=True)
    线程.start()
    项=线程登记项(编号,名字,线程)
    线程登记[编号].append(项)
    return 项


def 运转定时堆():
    'D3 唯一线程。到点就地执行，回调异常记入定时错误后继续'
    while True:
        with 堆条件:
            while True:
                if 已关闭:
                    return
                if not 定时堆:
                    堆条件.wait()
                    continue
                到点,序号,回调=定时堆[0]
                if 序号 not in 在堆序号:
                    出堆(定时堆)
                    continue
                剩余=到点-单调时钟()
                if 剩余>0:
                    堆条件.wait(剩余)
                    continue
                出堆(定时堆)
                在堆序号.remove(序号)
                break
        try:
            回调()
        except Exception as 错误:
            #只留最近若干条，供自检读；无界堆积会随运行时间吃掉内存
            if len(定时错误)>=定时错误上限:
                del 定时错误[0]
            定时错误.append(错误)


def _确保D3():
    '定时堆线程只启一次'
    global D3线程,已关闭
    if D3线程 is not None and D3线程.is_alive():
        return
    with D3启动锁:
        if D3线程 is not None and D3线程.is_alive():
            return
        if 已关闭:
            raise 线程调度错误('调度器已关闭，不能再启动定时堆')
        D3线程=启动线程('D3',运转定时堆,'D3定时堆').线程


def _排入(延迟秒,回调):
    '把回调排进定时堆。延迟可以为 0，表示本次同步段结束后尽快执行'
    global 下个序号
    if 已关闭:
        raise 线程调度错误('调度器已关闭，不能再排期')
    _确保D3()
    with 堆条件:
        序号=下个序号
        下个序号+=1
        入堆(定时堆,(单调时钟()+延迟秒,序号,回调))
        在堆序号.add(序号)
        堆条件.notify()
    def 取消():
        '幂等。堆项留到出堆时跳过'
        with 堆条件:
            在堆序号.discard(序号)
    return 取消


def 排期(延迟毫秒,回调):
    '把回调排到 D3 定时堆上。零延迟等同排微任务。返回取消函数，取消后回调不再跑'
    if isinstance(延迟毫秒,bool) or not isinstance(延迟毫秒,(int,float)) or not 有限(延迟毫秒) or 延迟毫秒<0:
        raise 线程调度错误('延迟必须是非负有限数')
    if 延迟毫秒==0:
        return 排微任务(回调)
    return _排入(延迟毫秒/1000,回调)


def 排微任务(回调):
    '把回调排到当前同步段结束之后。零延迟复用同一个 D3 定时堆，不另起线程'
    return _排入(0.0,回调)


def 排间隔(间隔毫秒,回调):
    '按固定间隔重复跑，返回幂等取消器。间隔从每次回调结束时重新计时'
    if isinstance(间隔毫秒,bool) or not isinstance(间隔毫秒,(int,float)) or not 有限(间隔毫秒) or 间隔毫秒<=0:
        raise 线程调度错误('间隔必须是正有限数')
    已停=[False]#取消标记
    当前=[None]#这一拍的取消器

    def 再排():
        '排下一拍。已取消就不再排'
        if 已停[0]:
            return
        当前[0]=_排入(间隔毫秒/1000,跑一拍)

    def 跑一拍():
        '跑一次回调，再排下一拍'
        if 已停[0]:
            return
        try:
            回调()
        finally:
            再排()

    再排()

    def 停止():
        '幂等取消'
        if 已停[0]:
            return
        已停[0]=True
        if 当前[0] is not None:
            当前[0]()
            当前[0]=None
    return 停止


def 关闭调度(超时毫秒=默认等待毫秒):
    '停掉定时堆并拒绝新的排期与线程。到点仍有线程存活就抛错'
    global 已关闭,D3线程
    with D3启动锁:
        已关闭=True
        with 堆条件:
            在堆序号.clear()
            定时堆.clear()
            堆条件.notify_all()
        线程=D3线程
        D3线程=None
    if 线程 is not None:
        线程.join(超时毫秒/1000.0)
        if 线程.is_alive():
            raise 线程调度错误('D3 定时堆在等待上限内没有结束')


def 等待排空(超时毫秒=默认等待毫秒):
    '等待已登记线程结束并从登记里移除。到点仍存活就抛错，不当作已停止'
    截止=单调时钟()+超时毫秒/1000.0
    剩余=[]
    for 编号 in sorted(允许编号):
        for 项 in list(线程登记[编号]):
            项.线程.join(max(0.0,截止-单调时钟()))
            if 项.线程.is_alive():
                剩余.append(项)
                线程登记[编号].remove(项)
            else:
                线程登记[编号].remove(项)
    if len(剩余)>0:
        raise 线程调度错误('以下线程在等待上限内没有结束: '+', '.join(项.编号+'/'+项.名字 for 项 in 剩余))


__all__=[
    '线程登记项','允许编号','定时错误','启动线程','排期','排微任务',
    '关闭调度','等待排空',
]
