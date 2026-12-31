'把一个完整 Turn 的耐久尝试生命周期折叠为精确 token 计量'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类, replace as 替换

lazy from ...llm import 助手流工具

__all__=['回合折叠器']


@数据类(frozen=True)
class 消息路由:
    '助手来源上的提供方与模型。写进用量时组回 provider 与 model'
    提供方:str
    模型:str


@数据类(frozen=True)
class 归一尝试:
    '一次尝试已校验的用量。缓存与推理只在提供方报了那个桶时才有值'
    输入:int
    输出:int
    总量:int
    缓存读:int|None=None
    缓存写:int|None=None
    推理:int|None=None
    路由:消息路由|None=None

    @classmethod
    def 从用量(类,用量:object,路由:消息路由|None=None)->归一尝试|None:
        '校验并归一一次尝试用量。任一计数不合规就交回 None'
        #输入和输出必须是计数。推理在场时不得大于输出，因为它算在输出里
        if not isinstance(用量,dict):
            return None
        输入=用量.get('inputTokens')
        输出=用量.get('outputTokens')
        缓存读=用量.get('cacheReadTokens')
        缓存写=用量.get('cacheWriteTokens')
        推理=用量.get('reasoningTokens')
        总量=用量.get('totalTokens')
        if not 回合令牌计量.是计数(输入) or not 回合令牌计量.是计数(输出):
            return None
        if 缓存读 is not None and not 回合令牌计量.是计数(缓存读):
            return None
        if 缓存写 is not None and not 回合令牌计量.是计数(缓存写):
            return None
        if 推理 is not None and (not 回合令牌计量.是计数(推理) or 推理>输出):
            return None
        #已知提示是输入加在场的缓存桶
        已知提示=输入
        if 缓存读 is not None:
            已知提示+=缓存读
        if 缓存写 is not None:
            已知提示+=缓存写
        #有总量时，精确提示不得小于已知提示。两个缓存桶都在时还必须相等
        if 总量 is not None:
            if not 回合令牌计量.是计数(总量):
                return None
            精确提示=总量-输出
            if not 回合令牌计量.是计数(精确提示) or 精确提示<已知提示:
                return None
            if 缓存读 is not None and 缓存写 is not None and 精确提示!=已知提示:
                return None
            精确总量=总量
        #没有总量时，两个缓存桶都必须在，总量由它们加输出推出
        else:
            if 缓存读 is None or 缓存写 is None:
                return None
            精确总量=已知提示+输出
        return 类(输入,输出,精确总量,缓存读,缓存写,推理,路由)


@数据类(frozen=True)
class 回合令牌用量:
    '一个完整回合的精确 token 记账。缓存、推理与路由只在每次尝试都报了时才公布'
    未缓存输入:int
    输出:int
    总量:int
    缓存读:int|None=None
    缓存写:int|None=None
    推理:int|None=None
    路由:tuple=()

    @classmethod
    def 聚合(类,尝试列表:list)->回合令牌用量|None:
        '把多次归一尝试聚合成整轮用量。一次都没有就交回 None'
        if len(尝试列表)==0:
            return None
        输入=sum(尝试项.输入 for 尝试项 in 尝试列表)
        输出=sum(尝试项.输出 for 尝试项 in 尝试列表)
        总量=sum(尝试项.总量 for 尝试项 in 尝试列表)
        #缓存或推理只要某次没有，这一轮就不公布那个桶
        缓存读=回合令牌计量.全有才求和([尝试项.缓存读 for 尝试项 in 尝试列表])
        缓存写=回合令牌计量.全有才求和([尝试项.缓存写 for 尝试项 in 尝试列表])
        推理=回合令牌计量.全有才求和([尝试项.推理 for 尝试项 in 尝试列表])
        #路由要每次都有才公布，同一提供方和模型只留一条
        路由=()
        路由列表=[尝试项.路由 for 尝试项 in 尝试列表]
        if all(尝试项 is not None for 尝试项 in 路由列表):
            唯一={}
            for 尝试项 in 路由列表:
                唯一[(尝试项.提供方,尝试项.模型)]=尝试项
            路由=tuple(唯一.values())
        return 类(输入,输出,总量,缓存读,缓存写,推理,路由)

    def 成字典(自身)->dict:
        '写进聊天页脚时按原键组回。缺席的桶不写入'
        结果={
            'uncachedInputTokens':自身.未缓存输入,
            'outputTokens':自身.输出,
            'totalTokens':自身.总量,
        }
        if 自身.缓存读 is not None:
            结果['cacheReadTokens']=自身.缓存读
        if 自身.缓存写 is not None:
            结果['cacheWriteTokens']=自身.缓存写
        if 自身.推理 is not None:
            结果['reasoningTokens']=自身.推理
        if len(自身.路由)>0:
            结果['routes']=[{'provider':路由.提供方,'model':路由.模型} for 路由 in 自身.路由]
        return 结果


@数据类(frozen=True)
class 尝试状态:
    '折叠一条回合时的尝试态。种类是 idle、open、finishClosed 或 settled'
    种类:str
    回合:object=None
    步骤:object=None
    样本:object=None
    落定来源:str|None=None

    def 同尝试(自身,回合:object,步骤:object)->bool:
        '状态是否对应该回合与步骤'
        return 自身.回合==回合 and 自身.步骤==步骤


class 回合令牌计量:
    '按耐久事件折叠一个完整回合的尝试生命周期'
    @staticmethod
    def 是计数(待测值:object)->bool:
        '非负整数计数'
        return isinstance(待测值,int) and not isinstance(待测值,bool) and 待测值>=0

    @staticmethod
    def 全有才求和(值列表:list)->int|None:
        '每一项都是计数才求和，否则这一轮不公布该桶'
        for 值 in 值列表:
            if not 回合令牌计量.是计数(值):
                return None
        return sum(值列表)

    @staticmethod
    def 取消息路由(消息:object)->消息路由|None:
        '从助手消息来源取提供方与模型。任一为空就不算有路由'
        来源=消息.get('source') if isinstance(消息,dict) else None
        if not isinstance(来源,dict):
            return None
        提供方=来源.get('provider')
        模型=来源.get('model')
        if isinstance(提供方,str) and 提供方!='' and isinstance(模型,str) and 模型!='':
            return 消息路由(提供方,模型)
        return None

    @staticmethod
    def 流用量(流:list)->object:
        '从嵌入流末次 usage 块取用量'
        用量块=助手流工具.末条助手流块(流,'usage')
        if 用量块 is None:
            return None
        return 用量块.get('usage')


class 回合折叠器:
    '逐条读回合事件并攒下归一尝试。任何边界缺失或用量不合规都使整轮不披露'
    def __init__(自身):
        '回合从 idle 开始，结束标志与作废标志都还空着'
        自身.状态=尝试状态('idle')
        自身.尝试列表=[]
        自身.回合=None
        自身.已见结束=False
        自身.无效=False

    def 关闭开放(自身,路由:消息路由|None=None)->bool:
        '归一成功才把这次 open 尝试收进列表'
        if 自身.状态.种类!='open' or 自身.状态.样本 is None:
            return False
        归一=归一尝试.从用量(自身.状态.样本,路由)
        if 归一 is None:
            return False
        自身.尝试列表.append(归一)
        return True

    def 折(自身,事件:object):
        '折一条事件。已经判无效就不再读后面的事件'
        if 自身.无效:
            return
        类型=事件.get('type') if isinstance(事件,dict) else getattr(事件,'type',None)
        数据=事件.get('data') if isinstance(事件,dict) else getattr(事件,'data',{})
        if not isinstance(数据,dict):
            数据={}
        #turn/start 只能出现在还没有回合、且仍是 idle 的时候
        if 类型=='turn/start':
            if 自身.回合 is not None or 自身.状态.种类!='idle':
                自身.无效=True
            else:
                自身.回合=数据.get('turn')
            return
        #还没见到 turn/start 就来了别的事件，整轮作废
        if 自身.回合 is None:
            自身.无效=True
            return
        #turn/end 必须对上这个回合，并且没有还开着的尝试
        if 类型=='turn/end':
            if 数据.get('turn')!=自身.回合 or 自身.状态.种类!='idle' or 自身.已见结束:
                自身.无效=True
            else:
                自身.已见结束=True
            return
        #结束后再来事件就作废
        if 自身.已见结束:
            自身.无效=True
            return
        #step/start 只从 idle 打开这一步
        if 类型=='step/start':
            if 数据.get('turn')!=自身.回合 or 自身.状态.种类!='idle':
                自身.无效=True
            else:
                自身.状态=尝试状态('open',自身.回合,数据.get('step'))
            return
        #retry-started 只接在由重试结算过的同一步上，并重新打开
        if 类型=='llm/retry-started':
            if (数据.get('turn')!=自身.回合
                    or 自身.状态.种类!='settled'
                    or 自身.状态.落定来源!='retry'
                    or not 自身.状态.同尝试(数据.get('turn'),数据.get('step'))):
                自身.无效=True
            else:
                自身.状态=尝试状态('open',自身.回合,数据.get('step'))
            return
        #助手尝试取出用量样本后立刻关闭。关不上就作废
        if 类型=='assistant/attempt':
            if (数据.get('turn')!=自身.回合
                    or 自身.状态.种类!='open'
                    or not 自身.状态.同尝试(数据.get('turn'),数据.get('step'))):
                自身.无效=True
                return
            样本=回合令牌计量.流用量(数据.get('stream') or [])
            if 样本 is None:
                样本=自身.状态.样本
            自身.状态=尝试状态('open',自身.回合,数据.get('step'),样本)
            if not 自身.关闭开放():
                自身.无效=True
            else:
                自身.状态=尝试状态('finishClosed',自身.回合,数据.get('step'))
            return
        #助手消息优先用消息上的用量，否则退回嵌入流，并带上路由再关闭
        if 类型=='assistant/message':
            if (数据.get('turn')!=自身.回合
                    or 自身.状态.种类!='open'
                    or not 自身.状态.同尝试(数据.get('turn'),数据.get('step'))):
                自身.无效=True
                return
            if 'usage' not in 数据:
                样本=回合令牌计量.流用量(数据.get('stream') or [])
            else:
                样本=数据['usage']
            if 样本 is not None:
                自身.状态=替换(自身.状态,样本=样本)
            路由=回合令牌计量.取消息路由(数据.get('message') or {})
            if not 自身.关闭开放(路由):
                自身.无效=True
            else:
                自身.状态=尝试状态('settled',自身.回合,数据.get('step'),落定来源='message')
            return
        #重试事件把当前尝试结算掉。已经结算过就不能再关一次
        if 类型=='llm/retry':
            if (数据.get('turn')!=自身.回合 or 自身.状态.种类=='idle'
                    or not 自身.状态.同尝试(数据.get('turn'),数据.get('step'))):
                自身.无效=True
                return
            if 自身.状态.种类=='settled' or (自身.状态.种类=='open' and not 自身.关闭开放()):
                自身.无效=True
            if not 自身.无效:
                自身.状态=尝试状态('settled',自身.回合,数据.get('step'),落定来源='retry')
            return
        #步结束时若还开着就先关闭，然后回到 idle
        if 类型=='step/end':
            if (数据.get('turn')!=自身.回合 or 自身.状态.种类=='idle'
                    or not 自身.状态.同尝试(数据.get('turn'),数据.get('step'))):
                自身.无效=True
                return
            if 自身.状态.种类=='open' and not 自身.关闭开放():
                自身.无效=True
            if not 自身.无效:
                自身.状态=尝试状态('idle')

    def 收尾(自身)->回合令牌用量|None:
        '没走完、中途作废，或结束时还有未收的尝试，就不披露'
        if 自身.无效 or not 自身.已见结束 or 自身.状态.种类!='idle':
            return None
        return 回合令牌用量.聚合(自身.尝试列表)

    @classmethod
    def 派生用量(类,事件列表:list)->dict|None:
        '只接受走完且每次尝试都能归一的回合。交出聊天页脚用的原键字典'
        折叠器=类()
        for 事件 in 事件列表:
            折叠器.折(事件)
        用量=折叠器.收尾()
        return None if 用量 is None else 用量.成字典()

