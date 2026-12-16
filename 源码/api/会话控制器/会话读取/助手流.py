'为重连 Web 跟随者保留的进程内助手状态'
from ....模型后端.llm import 助手流累加器

__all__=['会话助手流累加器','空助手流基线']

空助手流基线={'revision':0}

class 会话助手流累加器:
    '折叠稠密智能体帧，并为每个已接受修订物化一份共享不可变重连基线'

    def __init__(自身):
        '空累加器'
        自身._活动尝试=None
        自身._修订=0
        自身._快照值=dict(空助手流基线)
        自身._脏=False

    def 接受帧(自身,帧,耐久游标):
        '折叠来自当前已附着智能体生命周期的一帧受信任帧。帧为 dict'
        #修订回到 1 是新生命周期，丢掉上一轮尝试
        if 帧['type']=='start' and 帧['revision']==1 and 自身._修订!=0:
            自身._活动尝试=None
            自身._修订=0
        #修订不连续就跳到该帧，这一帧不再折叠
        if 帧['revision']!=自身._修订+1:
            自身._活动尝试=None
            自身._修订=帧['revision']
            自身._脏=True
            return
        自身._修订=帧['revision']
        类型=帧['type']
        if 类型=='start':
            自身._活动尝试={
                'attemptId':帧['attemptId'],
                'startedAfterSeq':耐久游标,
                'turn':帧['turn'],
                'step':帧['step'],
                'stream':助手流累加器(),
                'nextIndex':0,
            }
        elif 类型=='chunk':
            尝试=自身._活动尝试
            #尝试缺失、换了尝试或序号断了，就丢掉活动尝试
            if (
                尝试 is None
                or 尝试['attemptId']!=帧['attemptId']
                or 帧['index']!=尝试['nextIndex']
            ):
                自身._活动尝试=None
            else:
                尝试['stream'].推入({'time':帧['time'],'chunk':帧['chunk']})
                尝试['nextIndex']+=1
        elif 类型=='end':
            自身._活动尝试=None
        自身._脏=True

    def 读取快照(自身):
        '读取缓存的重连基线；状态变更后才物化'
        if not 自身._脏:
            return 自身._快照值
        基线={'revision':自身._修订}
        if 自身._活动尝试 is not None:
            活动=自身._活动尝试
            基线['activeAttempt']={
                'attemptId':活动['attemptId'],
                'startedAfterSeq':活动['startedAfterSeq'],
                'turn':活动['turn'],
                'step':活动['step'],
                'nextIndex':活动['nextIndex'],
                'stream':活动['stream'].快照(),
            }
        自身._快照值=基线
        自身._脏=False
        return 基线
