'实时会话投影控制流'
import threading
from collections import deque

__all__=['会话控制控制器']

class _控制队列:
    '缓冲控制帧'
    def __init__(自身):
        '建立空缓冲'
        自身._缓冲=deque()
        自身._事件=threading.Event()
        自身._已结束=False

    def 推入帧(自身,帧):
        '结束后丢弃，否则入队并唤醒'
        if 自身._已结束:
            return
        自身._缓冲.append(帧)
        自身._事件.set()

    def 结束队列(自身):
        '标记结束并唤醒等待方'
        自身._已结束=True
        自身._事件.set()

    def 迭代(自身):
        '有帧就产出，没有就等，结束后把剩余帧排空'
        while not 自身._已结束:
            帧=自身._缓冲.popleft() if 自身._缓冲 else None
            if 帧 is not None:
                yield 帧
                continue
            自身._事件.clear()
            if len(自身._缓冲)>0 or 自身._已结束:#清空后可能已有帧或已结束
                continue
            自身._事件.wait(0.05)
        while len(自身._缓冲)>0:
            帧=自身._缓冲.popleft()
            if 帧 is not None:
                yield 帧

class 会话控制控制器:
    '拥有宿主范围会话控制流'

    def __init__(自身,上下文):
        '订阅投影变化'
        自身._上下文=上下文
        自身._流集合=set()
        def 投影变更(会话,键,值,序号):
            '投影一变就向各代推一帧'
            自身._广播帧({'type':'projection','sessionId':会话.id,'key':键,'value':值,'seq':序号})
        def 拆除控制():
            '宿主拆除时调用'
            自身._拆除()
        上下文.sessionProjections.变更时(投影变更)#上游 onChanged
        上下文.副作用(拆除控制,'session-controller.control')

    def _拆除(自身):
        '插件拆除不再结束正在读的控制流'
        return

    def control(自身,信号=None):
        '先交出基线，再交出之后到达的帧'
        队列=_控制队列()
        自身._流集合.add(队列)
        try:
            yield {'type':'baseline','value':自身._基线()}
            yield from 队列.迭代()
        finally:
            自身._流集合.discard(队列)
            队列.结束队列()

    def _基线(自身):
        '此刻读出全部会话的投影基线'
        投影表={}
        for 会话 in 自身._上下文.sessions.列出():
            快照=自身._上下文.sessionProjections.快照(会话)
            投影表[会话.id]={'asOfSeq':快照['asOfSeq'],'values':快照['values']}
        return {'projections':投影表}

    def _广播帧(自身,帧):
        '向全部代推送'
        for 控制流 in 自身._流集合:
            控制流.推入帧(帧)
