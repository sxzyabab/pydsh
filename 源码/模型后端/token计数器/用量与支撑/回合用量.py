'把一个完整 Turn 的耐久尝试生命周期折叠为精确 token 计量'
from dataclasses import dataclass as 数据类,replace as 替换
from ...llm import 末次助手流块

__all__=['派生回合令牌用量']#仅中文公开名

@数据类(frozen=True)
class 消息路由:
    '助手来源上的提供方与模型。写进用量时组回 provider 与 model'
    提供方:str
    模型:str

@数据类(frozen=True)
class 尝试状态:
    '折叠一条回合时的尝试态。样本与落定来源只在有值时才有'
    种类:str
    回合:object=None
    步骤:object=None
    样本:object=None
    落定来源:object=None

def _是计数(待测值):
    '按 JS 安全整数上限判断非负计数'
    return isinstance(待测值,int) and not isinstance(待测值,bool) and 待测值>=0 and abs(待测值)<=9007199254740991

def _安全求和(值列表):
    '求和；溢出安全整数则失败'
    合计=0
    for 计数 in 值列表:
        合计+=计数
        if isinstance(合计,bool) or not isinstance(合计,int) or abs(合计)>9007199254740991:
            return None
    return 合计

def _消息路由(消息):
    '从助手消息来源取提供方/模型路由'
    来源=消息.get('source') if isinstance(消息,dict) else None
    if not isinstance(来源,dict):
        return None
    提供方=来源.get('provider')
    模型=来源.get('model')
    if isinstance(提供方,str) and 提供方!='' and isinstance(模型,str) and 模型!='':
        路由=消息路由(提供方,模型)
        return {'provider':路由.提供方,'model':路由.模型}
    return None

def _流用量(流):
    '从嵌入流末次 usage 块取用量'
    用量块=末次助手流块(流,'usage')
    if 用量块 is None:
        return None
    return 用量块.get('usage')

def _归一用量(用量,路由=None):
    '校验并归一一次尝试用量'
    #输入和输出必须是计数。推理在场时不得大于输出，因为它算在输出里
    if not isinstance(用量,dict):
        return None
    输入=用量.get('inputTokens')
    输出=用量.get('outputTokens')
    缓存读=用量.get('cacheReadTokens')
    缓存写=用量.get('cacheWriteTokens')
    推理=用量.get('reasoningTokens')
    总量=用量.get('totalTokens')
    if not _是计数(输入) or not _是计数(输出):
        return None
    if 缓存读 is not None and not _是计数(缓存读):
        return None
    if 缓存写 is not None and not _是计数(缓存写):
        return None
    if 推理 is not None and (not _是计数(推理) or 推理>输出):
        return None
    #已知提示是输入加在场的缓存桶，溢出就失败
    已知提示=_安全求和([输入,*([缓存读] if 缓存读 is not None else []),*([缓存写] if 缓存写 is not None else [])])
    if 已知提示 is None:
        return None
    #有总量时，精确提示不得小于已知提示。两个缓存桶都在时还必须相等
    if 总量 is not None:
        if not _是计数(总量):
            return None
        精确提示=总量-输出
        if not _是计数(精确提示) or 精确提示<已知提示:
            return None
        if 缓存读 is not None and 缓存写 is not None and 精确提示!=已知提示:
            return None
        精确总量=总量
    #没有总量时，两个缓存桶都必须在，总量由它们加输出推出
    else:
        if 缓存读 is None or 缓存写 is None:
            return None
        推导=_安全求和([已知提示,输出])
        if 推导 is None:
            return None
        精确总量=推导
    结果={'inputTokens':输入,'outputTokens':输出,'totalTokens':精确总量}
    if 缓存读 is not None:
        结果['cacheReadTokens']=缓存读
    if 缓存写 is not None:
        结果['cacheWriteTokens']=缓存写
    if 推理 is not None:
        结果['reasoningTokens']=推理
    if 路由 is not None:
        结果['route']=路由
    return 结果

def _聚合尝试(尝试列表):
    '把多次归一尝试聚合成整轮用量'
    if len(尝试列表)==0:
        return None
    #输入、输出、总量有一次溢出，整轮就没有用量
    输入=_安全求和([尝试项['inputTokens'] for 尝试项 in 尝试列表])
    输出=_安全求和([尝试项['outputTokens'] for 尝试项 in 尝试列表])
    总量=_安全求和([尝试项['totalTokens'] for 尝试项 in 尝试列表])
    if 输入 is None or 输出 is None or 总量 is None:
        return None
    #缓存或推理只要某次没有，这一轮就不公布那个桶
    缓存读列表=[尝试项.get('cacheReadTokens') for 尝试项 in 尝试列表]
    缓存写列表=[尝试项.get('cacheWriteTokens') for 尝试项 in 尝试列表]
    推理列表=[尝试项.get('reasoningTokens') for 尝试项 in 尝试列表]
    缓存读=_安全求和(缓存读列表) if all(_是计数(尝试项) for 尝试项 in 缓存读列表) else None
    缓存写=_安全求和(缓存写列表) if all(_是计数(尝试项) for 尝试项 in 缓存写列表) else None
    推理=_安全求和(推理列表) if all(_是计数(尝试项) for 尝试项 in 推理列表) else None
    #路由要每次都有才公布，同一提供方和模型只留一条
    路由列表=[尝试项.get('route') for 尝试项 in 尝试列表]
    路由=None
    if all(尝试项 is not None for 尝试项 in 路由列表):
        唯一={}
        for 尝试项 in 路由列表:
            唯一[f"{尝试项['provider']}\0{尝试项['model']}"]=尝试项
        路由=list(唯一.values())
    结果={'uncachedInputTokens':输入,'outputTokens':输出,'totalTokens':总量}
    if 缓存读 is not None:
        结果['cacheReadTokens']=缓存读
    if 缓存写 is not None:
        结果['cacheWriteTokens']=缓存写
    if 推理 is not None:
        结果['reasoningTokens']=推理
    if 路由 is not None:
        结果['routes']=路由
    return 结果

def _同尝试(状态,回合,步骤):
    '状态是否对应该回合与步骤'
    return 状态.回合==回合 and 状态.步骤==步骤

def 派生回合令牌用量(事件列表):
    '只接受走完且每次尝试都能归一的回合'
    #回合从 idle 开始。关掉的尝试先攒着，等 turn/end 再聚合
    状态=尝试状态('idle')
    尝试列表=[]
    回合=None
    已见结束=False
    无效=False

    def 关闭开放(路由=None):
        '归一成功才把这次 open 尝试收进列表'
        if 状态.种类!='open' or 状态.样本 is None:
            return False
        归一=_归一用量(状态.样本,路由)
        if 归一 is None:
            return False
        尝试列表.append(归一)
        return True

    for 事件 in 事件列表:
        #已经判无效就不再读后面的事件
        if 无效:
            break
        类型=事件.get('type') if isinstance(事件,dict) else getattr(事件,'type',None)
        数据=事件.get('data') if isinstance(事件,dict) else getattr(事件,'data',{})
        if not isinstance(数据,dict):
            数据={}
        #turn/start 只能出现在还没有回合、且仍是 idle 的时候
        if 类型=='turn/start':
            if 回合 is not None or 状态.种类!='idle':
                无效=True
            else:
                回合=数据.get('turn')
            continue
        #还没见到 turn/start 就来了别的事件，整轮作废
        if 回合 is None:
            无效=True
            break
        #turn/end 必须对上这个回合，并且没有还开着的尝试
        if 类型=='turn/end':
            if 数据.get('turn')!=回合 or 状态.种类!='idle' or 已见结束:
                无效=True
            else:
                已见结束=True
            continue
        #结束后再来事件就作废
        if 已见结束:
            无效=True
            break
        #step/start 只从 idle 打开这一步
        if 类型=='step/start':
            if 数据.get('turn')!=回合 or 状态.种类!='idle':
                无效=True
            else:
                状态=尝试状态('open',回合,数据.get('step'))
            continue
        #retry-started 只接在由重试结算过的同一步上，并重新打开
        if 类型=='llm/retry-started':
            if (数据.get('turn')!=回合
                or 状态.种类!='settled'
                or 状态.落定来源!='retry'
                or not _同尝试(状态,数据.get('turn'),数据.get('step'))):
                无效=True
            else:
                状态=尝试状态('open',回合,数据.get('step'))
            continue
        #助手尝试取出用量样本后立刻关闭。关不上就作废
        if 类型=='assistant/attempt':
            if (数据.get('turn')!=回合
                or 状态.种类!='open'
                or not _同尝试(状态,数据.get('turn'),数据.get('step'))):
                无效=True
                continue
            样本=_流用量(数据.get('stream') or [])
            if 样本 is None:
                样本=状态.样本
            状态=尝试状态('open',回合,数据.get('step'))
            if 样本 is not None:
                状态=替换(状态,样本=样本)
            if not 关闭开放():
                无效=True
            else:
                状态=尝试状态('finishClosed',回合,数据.get('step'))
            continue
        #助手消息优先用消息上的用量，否则退回嵌入流，并带上路由再关闭
        if 类型=='assistant/message':
            if (数据.get('turn')!=回合
                or 状态.种类!='open'
                or not _同尝试(状态,数据.get('turn'),数据.get('step'))):
                无效=True
                continue
            if 'usage' not in 数据:
                样本=_流用量(数据.get('stream') or [])
            else:
                样本=数据['usage']
            if 样本 is not None:
                状态=替换(状态,样本=样本)
            路由=_消息路由(数据.get('message') or {})
            if not 关闭开放(路由):
                无效=True
            else:
                状态=尝试状态('settled',回合,数据.get('step'),落定来源='message')
            continue
        #重试事件把当前尝试结算掉。已经结算过就不能再关一次
        if 类型=='llm/retry':
            if (数据.get('turn')!=回合 or 状态.种类=='idle'
                or not _同尝试(状态,数据.get('turn'),数据.get('step'))):
                无效=True
                continue
            if 状态.种类=='settled' or (状态.种类=='open' and not 关闭开放()):
                无效=True
            if not 无效:
                状态=尝试状态('settled',回合,数据.get('step'),落定来源='retry')
            continue
        #步结束时若还开着就先关闭，然后回到 idle
        if 类型=='step/end':
            if (数据.get('turn')!=回合 or 状态.种类=='idle'
                or not _同尝试(状态,数据.get('turn'),数据.get('step'))):
                无效=True
                continue
            if 状态.种类=='open' and not 关闭开放():
                无效=True
            if not 无效:
                状态=尝试状态('idle')
    #没走完、中途作废，或结束时还有未收的尝试，就不披露
    if 无效 or not 已见结束 or 状态.种类!='idle':
        return None
    return _聚合尝试(尝试列表)
