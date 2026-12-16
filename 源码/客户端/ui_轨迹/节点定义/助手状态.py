from ....模型后端.llm import 助手流首令牌时间#定稿流的首 token
from .轨迹表投影 import 空助手块,是否令牌增量,转助手块,转助手块列表#块与失败

__all__=[
    '初始状态','压缩块','块可见','累加用量','更新块',
    '结算计时','结算消息','闭合边界',
]

def 初始状态(回合,步号,起始序号,起始时间,已开始):
    '一步助手的空状态'
    return {
        'turn':回合,
        'step':步号,
        'startSeq':起始序号,
        'startTime':起始时间,
        'started':已开始,
        'blocks':[],
        'visibleBlocks':0,
        'firstVisibleSeq':None,
        'firstVisibleTime':None,
        'firstTokenTime':None,
        'final':None,
        'usage':None,
        'retry':None,
        'stepEnd':None,
    }

def 压缩块(块列表):
    '丢掉还没填上的空位'
    return [块 for 块 in 块列表 if 块 is not None]

def 块可见(块):
    '工具调用不算可见正文；空文本也不算'
    if 块 is None or not isinstance(块,dict) or 块.get('kind')=='tool-call':
        return False
    if 块.get('kind') in ('text','reasoning'):
        return str(块.get('text') or '').strip()!=''
    return True

def 累加用量(当前,下一):
    '把一次 usage 块加进已有用量'
    结果={
        'inputTokens':(0 if not isinstance(当前,dict) else 当前.get('inputTokens') or 0)+(下一.get('inputTokens') or 0),
        'outputTokens':(0 if not isinstance(当前,dict) else 当前.get('outputTokens') or 0)+(下一.get('outputTokens') or 0),
    }
    当前读=None if not isinstance(当前,dict) else 当前.get('cacheReadTokens')
    下一读=下一.get('cacheReadTokens')
    if 当前读 is not None or 下一读 is not None:
        结果['cacheReadTokens']=(当前读 or 0)+(下一读 or 0)
    当前写=None if not isinstance(当前,dict) else 当前.get('cacheWriteTokens')
    下一写=下一.get('cacheWriteTokens')
    if 当前写 is not None or 下一写 is not None:
        结果['cacheWriteTokens']=(当前写 or 0)+(下一写 or 0)
    当前推理=None if not isinstance(当前,dict) else 当前.get('reasoningTokens')
    下一推理=下一.get('reasoningTokens')
    if 当前推理 is not None or 下一推理 is not None:
        结果['reasoningTokens']=(当前推理 or 0)+(下一推理 or 0)
    return 结果

def 更新块(状态,块,序号,时间):
    '把一条流式块折进助手状态'
    #usage 只累加用量，不改块列表
    if 块.get('type')=='usage':
        改=dict(状态)
        改['usage']=累加用量(状态.get('usage'),块.get('usage') or {})
        return 改
    #按块类型改对应下标；不认识的类型保持原状态
    块列表=list(状态.get('blocks') or [])
    改下标=-1
    先前可见=False
    类型=块.get('type')
    if 类型=='block-start':
        改下标=块.get('index') or 0
        while len(块列表)<=改下标:
            块列表.append(None)
        先前可见=块可见(块列表[改下标])
        块列表[改下标]=空助手块(块.get('blockType'))
    elif 类型=='text-delta':
        改下标=块.get('index') or 0
        while len(块列表)<=改下标:
            块列表.append(None)
        先前=块列表[改下标]
        先前可见=块可见(先前)
        原文=先前.get('text') if isinstance(先前,dict) and 先前.get('kind')=='text' else ''
        块列表[改下标]={'kind':'text','text':(原文 or '')+(块.get('text') or '')}
    elif 类型=='reasoning-delta':
        改下标=块.get('index') or 0
        while len(块列表)<=改下标:
            块列表.append(None)
        先前=块列表[改下标]
        先前可见=块可见(先前)
        原文=先前.get('text') if isinstance(先前,dict) and 先前.get('kind')=='reasoning' else ''
        块列表[改下标]={'kind':'reasoning','text':(原文 or '')+(块.get('text') or '')}
    elif 类型=='tool-call-delta':
        改下标=块.get('index') or 0
        while len(块列表)<=改下标:
            块列表.append(None)
        先前=块列表[改下标]
        先前可见=块可见(先前)
        if isinstance(先前,dict) and 先前.get('kind')=='tool-call':
            基=先前
        else:
            基={'kind':'tool-call','callId':'','name':'','argsRaw':''}
        块列表[改下标]={
            'kind':'tool-call',
            'callId':基.get('callId') or str(块.get('id') or ''),
            'name':块.get('name') if 块.get('name') is not None else 基.get('name') or '',
            'argsRaw':(基.get('argsRaw') or '')+(块.get('argumentsDelta') or ''),
        }
    elif 类型=='block-end':
        改下标=块.get('index') or 0
        while len(块列表)<=改下标:
            块列表.append(None)
        先前可见=块可见(块列表[改下标])
        块列表[改下标]=转助手块(块.get('block') or {})
    else:
        return 状态
    #可见块从无到有时记下第一次可见和第一次 token
    可见数=(状态.get('visibleBlocks') or 0)-(1 if 先前可见 else 0)+(1 if 块可见(块列表[改下标]) else 0)
    改=dict(状态)
    改['blocks']=块列表
    改['visibleBlocks']=可见数
    if 可见数>0 and 状态.get('firstVisibleSeq') is None:
        改['firstVisibleSeq']=序号
        改['firstVisibleTime']=时间
    if 是否令牌增量(块) and 状态.get('firstTokenTime') is None:
        改['firstTokenTime']=时间
    return 改

def 结算计时(状态,事件):
    '这一步的首 token 以先到的为准'
    改=dict(状态)
    if 改.get('firstTokenTime') is None:
        流=(事件.get('data') or {}).get('stream') or []
        改['firstTokenTime']=助手流首令牌时间(流)
    return 改

def 结算消息(状态,匹配,事件):
    '定稿消息替换块，并记下用量'
    块列表=转助手块列表((事件.get('data') or {}).get('message',{}).get('content') or [])
    可见=0
    for 块 in 块列表:
        if 块可见(块):
            可见+=1
    改=结算计时(状态,事件)
    改['blocks']=块列表
    改['visibleBlocks']=可见
    改['final']=匹配
    改['usage']=(事件.get('data') or {}).get('usage')
    return 改

def 闭合边界(上下文):
    '步或回合已经关上时的结束点'
    状态=上下文.get('state') or {}
    步结束=状态.get('stepEnd') or {}
    if (步结束.get('event') or {}).get('type')=='step/end':
        return 步结束.get('event')
    起点=上下文.get('start') or {}
    匹配列表=上下文.get('matches') or []
    位置=起点.get('location')
    if 位置 is None and len(匹配列表)>0:
        位置=(匹配列表[-1] or {}).get('location')
    if isinstance(位置,dict) and 位置.get('kind')=='step' and isinstance(位置.get('step'),dict) and 位置['step'].get('status')=='closed':
        return 位置['step'].get('end')
    if isinstance(位置,dict) and 位置.get('kind') in ('step','turn') and isinstance(位置.get('turn'),dict) and 位置['turn'].get('status')=='closed':
        return 位置['turn'].get('end')
    return None
