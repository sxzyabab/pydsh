'为重连 Web 跟随者保留的进程内助手状态'
from __future__ import annotations
lazy from ....模型后端.llm import 助手流累积器

__all__=['会话助手流累加器','空助手流基线']

空助手流基线={'revision':0}

class 助手活动尝试:
    '正在折叠的一轮助手流尝试，序号推进后才继续折叠'
    def __init__(自身,尝试标识:object,开始后序号:int,回合:object,步骤:object,流:助手流累积器):
        '记下尝试身份与首个块序号'
        自身.尝试标识=尝试标识
        自身.开始后序号=开始后序号
        自身.回合=回合
        自身.步骤=步骤
        自身.流=流
        自身.下一序号=0

    def 接受块(自身,帧:dict)->bool:
        '尝试一致且序号连续时折入一块；否则交回假'
        if 自身.尝试标识!=帧['attemptId'] or 帧['index']!=自身.下一序号:
            return False
        自身.流 << {'time':帧['time'],'chunk':帧['chunk']}
        自身.下一序号+=1
        return True

    def 组快照基线(自身)->dict:
        '重连基线里的活动尝试字典'
        return {
            'attemptId':自身.尝试标识,
            'startedAfterSeq':自身.开始后序号,
            'turn':自身.回合,
            'step':自身.步骤,
            'nextIndex':自身.下一序号,
            'stream':自身.流.快照(),
        }

class 会话助手流累加器:
    '折叠稠密智能体帧，并为每个已接受修订物化一份共享不可变重连基线'

    def __init__(自身):
        '空累加器'
        自身._活动尝试=None
        自身._修订=0
        自身._快照值=dict(空助手流基线)
        自身._脏=False

    def 接受帧(自身,帧:dict,耐久游标:int):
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
            自身._活动尝试=助手活动尝试(
                帧['attemptId'],
                耐久游标,
                帧['turn'],
                帧['step'],
                助手流累积器(),
            )
        elif 类型=='chunk':
            尝试=自身._活动尝试
            #尝试缺失、换了尝试或序号断了，就丢掉活动尝试
            if 尝试 is None or not 尝试.接受块(帧):
                自身._活动尝试=None
        elif 类型=='end':
            自身._活动尝试=None
        自身._脏=True

    def 读取快照(自身)->dict:
        '读取缓存的重连基线；状态变更后才物化'
        if not 自身._脏:
            return 自身._快照值
        基线={'revision':自身._修订}
        if 自身._活动尝试 is not None:
            基线['activeAttempt']=自身._活动尝试.组快照基线()
        自身._快照值=基线
        自身._脏=False
        return 基线
