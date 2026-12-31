'把会话事件折成一步的指标'
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from ...模型后端.llm import 助手流工具
lazy from .用量 import 上下文词数,输出词数,缓存命中率,缓存写词数,缓存读词数,是数
lazy from .折叠文本 import 有界文本,截断,调用参数
lazy from .合计 import 统计度量

__all__=[
    '调用上限','触发发送方','新状态','提问内容','折叠事件','工具区间并','步骤指标','回退状态',
    '统计调用','统计工具次','统计步骤',
]

调用上限=12
正文上限=16000
步正文预算=48000
回答预览上限=400
回答正文上限=16000
团队前缀=re.compile(r'^Team message from ([^:]+):')
智能体前缀=re.compile(r'^Agent (\S+) sent a message:')
不透明会话=re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',re.I)


@数据类(frozen=True)
class 统计调用:
    '一步里的一次工具调用'
    调用标识: object
    序号: object
    名称: object
    字符: object
    行数: object
    正文: object
    截断: bool
    错误: bool
    内层: bool
    毫秒: object
    开始时刻: object
    结束时刻: object
    提示: object
    增行: object
    删行: object
    之前: object
    之后: object
    参数: object

    @staticmethod
    def 从原始(值:dict)->统计调用:
        '折叠状态里的调用字典收成对象'
        return 统计调用(
            值.get('callId'),值.get('seq'),值.get('name'),值.get('chars'),值.get('lines'),
            值.get('text'),值.get('truncated') is True,值.get('error') is True,值.get('inner') is True,
            值.get('ms'),值.get('startedAt'),值.get('endedAt'),
            值.get('hint'),值.get('added'),值.get('removed'),值.get('before'),值.get('after'),值.get('args'),
        )


@数据类(frozen=True)
class 统计工具次:
    '一个工具名和它的次数'
    名称: object
    次数: int


@数据类(frozen=True)
class 统计步骤:
    '一步折完之后，表上要画的值'
    回合: object
    步骤: object
    开始时刻: object
    结束时刻: object
    上下文: object
    首词毫秒: object
    模型毫秒: object
    解码毫秒: object
    每秒词数: object
    输出: object
    工具毫秒: object
    工具墙钟: object
    工具次表: tuple
    调用表: tuple
    工具输出: object
    重试: int
    工具错误: int
    回答: object
    回答正文: object
    回答截断: bool
    缓存读: object
    缓存写: object
    缓存命中: object
    墙钟: object
    工具未完: int
    进行中: bool
    中断: bool
    中止: bool
    标记: object
    提示: object
    图片: tuple
    已关闭: bool
    关闭种类: object

    def 成度量(自身)->统计度量:
        '这一步交给度量格和时间条'
        return 统计度量(
            自身.进行中,自身.开始时刻,自身.墙钟,自身.首词毫秒,自身.模型毫秒,自身.工具毫秒,自身.工具墙钟,
            None,None,自身.工具未完,
            自身.上下文,自身.输出,自身.缓存命中,自身.缓存读,自身.缓存写,None,
            自身.每秒词数,自身.重试,自身.中断,自身.中止,
        )


def 是词增量(内容块:object)->bool:
    '这一块算不算第一个模型词'
    if not isinstance(内容块,dict):
        return False
    种类=内容块.get('type')
    if 种类 in ('text-delta','reasoning-delta'):
        return 内容块.get('text')!=''
    if 种类=='tool-call-delta':
        return 内容块.get('argumentsDelta')!='' or 'name' in 内容块
    return False


def 触发发送方(消息:object)->str|None:
    '队友或智能体通知正文前缀里的发送方。不透明会话号不算名字'
    if not isinstance(消息,dict):
        return None
    来源=消息.get('source') or {}
    种类=来源.get('kind')
    if 种类 not in ('agent-message','team-message'):
        return None
    文本=''
    for 内容块 in 消息.get('content') or []:
        if isinstance(内容块,dict) and 内容块.get('type')=='text':
            文本=文本+(内容块.get('text') or '')
    团队=团队前缀.match(文本)
    if 团队 is not None:
        发送名=团队.group(1)
        if 发送名 is None:
            return None
        return 发送名.strip()
    智能体=智能体前缀.match(文本)
    标识=None if 智能体 is None else 智能体.group(1)
    if 标识 is not None and 不透明会话.search(标识) is not None:
        return None
    return 标识


def 回答内容(消息:object)->dict|None:
    '一行预览、有界全文，以及全文是否被截'
    文本段=[]
    for 内容块 in (消息 or {}).get('content') or []:
        if isinstance(内容块,dict) and 内容块.get('type')=='text':
            文本段.append(内容块.get('text') or '')
    文本='\n'.join(文本段).strip()
    if 文本=='':
        return None
    return {
        'preview':文本 if len(文本)<=回答预览上限 else 文本[:回答预览上限],
        'body':文本 if len(文本)<=回答正文上限 else 文本[:回答正文上限],
        'truncated':len(文本)>回答正文上限,
    }


def 新状态(回合:object,步号:object,标记:str|None=None)->dict:
    '一步或一轮标记的空状态'
    return {
        'turn':回合,
        'step':步号,
        'startSeq':None,
        'startTime':None,
        'endTime':None,
        'ended':False,
        'firstTokenTime':None,
        'messageTime':None,
        'usage':None,
        'interrupted':False,
        'toolPairs':0,
        'toolMs':0,
        'toolOpen':0,
        'toolMissing':0,
        'pending':None,
        'tools':None,
        'calls':None,
        'starts':None,
        'retries':0,
        'toolErrors':0,
        'mark':标记,
        'prompt':None,
        'images':[],
        'closed':False,
        'closeKind':None,
        'trigger':None,
        'triggerSender':None,
        'answer':None,
        'answerBody':None,
        'answerTruncated':False,
    }


def 结果文本(内容:object)->str|None:
    '工具消息里的文本块，用换行接起来'
    文本段=[]
    for 内容块 in 内容 or []:
        if isinstance(内容块,dict) and 内容块.get('type')=='text':
            文本段.append(内容块.get('text') or '')
    if len(文本段)==0:
        return None
    return '\n'.join(文本段)


def 结果信息(内容:object)->dict:
    '一次工具结果的大小、行数和有界正文'
    文本=结果文本(内容)
    if 文本 is None:
        return {'chars':0,'lines':0,'text':None,'truncated':False}
    行=0
    for 字 in 文本:
        if 字=='\n':
            行=行+1
    if 文本=='' or 文本[-1]!='\n':
        行=行+1
    体=有界文本(文本,正文上限)
    return {'chars':len(文本),'lines':行,'text':体['text'],'truncated':体['truncated']}


def 提问内容(消息:object)->dict:
    '人写的提问收成一行，并带上持久图片'
    文本段=[]
    图片=[]
    for 内容块 in (消息 or {}).get('content') or []:
        if not isinstance(内容块,dict):
            continue
        if 内容块.get('type')=='text':
            文本段.append(内容块.get('text') or '')
        if 内容块.get('type')=='image':
            图片.append(内容块.get('attachment'))
    return {'text':截断(' '.join(文本段),400),'images':图片}


def 加工具(工具:dict|None,名称:object)->dict:
    '给这个名字加一次。同次数时保留第一次出现的顺序'
    下一状态={} if 工具 is None else dict(工具)
    下一状态[名称]=(下一状态.get(名称) or 0)+1
    return 下一状态


def 自有(记录:object,字段名:str)->bool:
    '只读这份记录自己的键'
    return isinstance(记录,dict) and 字段名 in 记录


def 是词块时间(流:object)->int|None:
    '定稿流里第一个词的时间'
    if not isinstance(流,(list,tuple)):
        return None
    return 助手流工具.助手流首令牌时间(流)


def 折叠事件(状态:dict|None,事件:object)->dict|None:
    '把一条会话事件折进步骤。窗口从半步中间开始时，没有起点也能记下上下文'
    if not isinstance(事件,dict):
        return 状态
    种类=事件.get('type')
    数据=事件.get('data') if isinstance(事件.get('data'),dict) else {}
    #一步开始只记下序号和时间
    if 种类=='step/start':
        下一状态=新状态(数据.get('turn'),数据.get('step'))
        下一状态['startSeq']=事件.get('seq')
        下一状态['startTime']=事件.get('time')
        return 下一状态
    #流式块里，用量覆盖旧值，第一个词记下时间
    if 种类=='assistant/live-chunk':
        下一状态=状态 if 状态 is not None else 新状态(数据.get('turn'),数据.get('step'))
        内容块=数据.get('chunk') or {}
        if 内容块.get('type')=='usage':
            出=dict(下一状态)
            出['usage']=内容块.get('usage')
            return 出
        if 下一状态.get('firstTokenTime') is None and 是词增量(内容块):
            出=dict(下一状态)
            出['firstTokenTime']=事件.get('time')
            return 出
        return 下一状态
    #尝试或定稿补首词时间；只有定稿才写回答
    if 种类 in ('assistant/attempt','assistant/message'):
        下一状态=dict(状态) if 状态 is not None else 新状态(数据.get('turn'),数据.get('step'))
        if 下一状态.get('firstTokenTime') is None:
            流时间=是词块时间(数据.get('stream'))
            if 是数(流时间):
                下一状态['firstTokenTime']=流时间
        if 种类=='assistant/attempt':
            return 下一状态
        if 下一状态.get('messageTime') is None:
            下一状态['messageTime']=事件.get('time')
        if 数据.get('usage') is not None:
            下一状态['usage']=数据['usage']
        下一状态['interrupted']=数据.get('interrupted') is True
        回答=回答内容(数据.get('message'))
        if 回答 is not None:
            下一状态['answer']=回答['preview']
            下一状态['answerBody']=回答['body']
            下一状态['answerTruncated']=回答['truncated']
        return 下一状态
    #工具调用先挂起，并记下参数
    if 种类=='tool/call':
        下一状态=状态 if 状态 is not None else 新状态(数据.get('turn'),数据.get('step'))
        调用标识=数据.get('callId')
        待办={} if 下一状态.get('pending') is None else dict(下一状态['pending'])
        已知=调用标识 in 待办
        待办[调用标识]=事件.get('time')
        名称=数据.get('name')
        调用表={} if 下一状态.get('calls') is None else dict(下一状态['calls'])
        if 调用标识 not in 调用表:
            条={
                'callId':调用标识,
                'seq':事件.get('seq'),
                'name':名称,
                'chars':None,
                'lines':None,
                'error':False,
                'inner':False,
                'text':None,
                'truncated':False,
                'ms':None,
                'startedAt':事件.get('time'),
                'endedAt':None,
            }
            条.update(调用参数(名称,数据.get('arguments')))
            调用表[调用标识]=条
        出=dict(下一状态)
        出['pending']=待办
        出['toolOpen']=下一状态.get('toolOpen') or 0 if 已知 else (下一状态.get('toolOpen') or 0)+1
        出['tools']=加工具(下一状态.get('tools'),名称)
        出['calls']=调用表
        return 出
    #模型重试只加次数
    if 种类=='llm/retry':
        下一状态=dict(状态) if 状态 is not None else 新状态(数据.get('turn'),数据.get('step'))
        下一状态['retries']=(0 if 状态 is None else 状态.get('retries') or 0)+1
        return 下一状态
    #代码模式派发开始只记子调用时间
    if 种类=='tool/ptc-dispatch-start':
        if 状态 is None:
            return 状态
        起点={} if 状态.get('starts') is None else dict(状态['starts'])
        起点[数据.get('subCallId')]=事件.get('time')
        出=dict(状态)
        出['starts']=起点
        return 出
    #代码模式派发结束写成一条内层调用
    if 种类=='tool/ptc-dispatch':
        if 状态 is None:
            return 状态
        名称=数据.get('name')
        信息=结果信息(数据.get('content'))
        子调用标识=数据.get('subCallId')
        开始=状态['starts'].get(子调用标识) if isinstance(状态.get('starts'),dict) else None
        调用表={} if 状态.get('calls') is None else dict(状态['calls'])
        条={
            'callId':子调用标识,
            'seq':事件.get('seq'),
            'name':名称,
            'chars':信息['chars'],
            'lines':信息['lines'],
            'text':信息['text'],
            'truncated':信息['truncated'],
            'error':数据.get('isError') is True,
            'inner':True,
            'ms':max(0,事件.get('time')-开始) if 是数(开始) and 是数(事件.get('time')) else None,
            'startedAt':开始 if 是数(开始) else None,
            'endedAt':事件.get('time'),
        }
        条.update(调用参数(名称,数据.get('arguments')))
        调用表[子调用标识]=条
        出=dict(状态)
        出['calls']=调用表
        出['tools']=加工具(状态.get('tools'),名称)
        if 数据.get('isError') is True:
            出['toolErrors']=(状态.get('toolErrors') or 0)+1
        return 出
    #工具结果配上耗时；对不上调用就记缺失
    if 种类=='tool/result':
        下一状态=状态 if 状态 is not None else 新状态(数据.get('turn'),数据.get('step'))
        消息=数据.get('message') or {}
        来源=消息.get('source') or {}
        调用标识=来源.get('callId')
        失败=消息.get('isError') is True
        之前=下一状态['calls'].get(调用标识) if isinstance(下一状态.get('calls'),dict) else None
        调用表={} if 下一状态.get('calls') is None else dict(下一状态['calls'])
        if 之前 is not None:
            条=dict(之前)
            条.update(结果信息(消息.get('content')))
            条['error']=失败 or 之前.get('error') is True
            if 是数(之前.get('startedAt')) and 是数(事件.get('time')):
                条['ms']=max(0,事件.get('time')-之前['startedAt'])
            条['endedAt']=事件.get('time')
            调用表[调用标识]=条
        出=dict(下一状态)
        if 失败:
            出['toolErrors']=(下一状态.get('toolErrors') or 0)+1
        派发=下一状态['pending'].get(调用标识) if isinstance(下一状态.get('pending'),dict) else None
        if not 是数(派发):
            出['calls']=调用表
            出['toolMissing']=(下一状态.get('toolMissing') or 0)+1
            return 出
        待办={}
        for 调用键,开始时刻 in (下一状态.get('pending') or {}).items():
            if 调用键!=调用标识:
                待办[调用键]=开始时刻
        出['calls']=调用表
        出['pending']=待办
        出['toolOpen']=max(0,(下一状态.get('toolOpen') or 0)-1)
        出['toolPairs']=(下一状态.get('toolPairs') or 0)+1
        出['toolMs']=(下一状态.get('toolMs') or 0)+max(0,事件.get('time')-派发)
        return 出
    #这一步结束
    if 种类=='step/end':
        下一状态=dict(状态) if 状态 is not None else 新状态(数据.get('turn'),数据.get('step'))
        下一状态['ended']=True
        下一状态['endTime']=事件.get('time')
        return 下一状态
    return 状态


def 调用列表(调用表:object)->tuple:
    '按调用顺序，单次和整步都有正文预算'
    if not isinstance(调用表,dict):
        return ()
    列=sorted(调用表.values(),key=lambda 条目:条目.get('seq') or 0)[:调用上限]
    已用=0
    出=[]
    for 调用 in 列:
        大小=0 if 调用.get('text') is None else len(调用['text'])
        if 大小==0 or 已用+大小<=步正文预算:
            已用=已用+大小
            出.append(统计调用.从原始(调用))
        else:
            条=dict(调用)
            条['text']=None
            条['truncated']=True
            出.append(统计调用.从原始(条))
    return tuple(出)


def 排序工具(工具:object)->tuple:
    '按次数从高到低。次数相同保留第一次出现的顺序'
    if not isinstance(工具,dict):
        return ()
    列=[统计工具次(名,次) for 名,次 in 工具.items()]
    列.sort(key=lambda 条目:条目.次数,reverse=True)
    return tuple(列)


def 工具区间并(调用列:object)->int|None:
    '既有开始又有结束的调用覆盖的墙钟。重叠只算一次'
    区间=[]
    for 调用 in 调用列 or []:
        if 是数(调用.开始时刻) and 是数(调用.结束时刻):
            区间.append((调用.开始时刻,调用.结束时刻))
    区间.sort(key=lambda 条目:条目[0])
    if len(区间)==0:
        return None
    总=0
    起,止=区间[0]
    for 下一始,下一止 in 区间[1:]:
        if 下一始>止:
            总=总+止-起
            起=下一始
            止=下一止
        elif 下一止>止:
            止=下一止
    return 总+止-起


def 输出字符(调用列:object)->int:
    '这一步推进下一提示词的工具结果字符'
    总=0
    for 调用 in 调用列:
        if 是数(调用.字符):
            总=总+调用.字符
    return 总


def 步骤指标(状态:dict)->统计步骤:
    '一步折完之后，表上要画的值'
    #首词、模型和速度从时间戳与用量推出来
    开始=状态.get('startTime')
    首词=状态.get('firstTokenTime')
    消息=状态.get('messageTime')
    上下文=上下文词数(状态.get('usage'))
    输出=输出词数(状态.get('usage'))
    首延迟=max(0,首词-开始) if 是数(开始) and 是数(首词) else None
    模型=max(0,消息-开始) if 是数(开始) and 是数(消息) else None
    解码=max(0,消息-首词) if 是数(首词) and 是数(消息) else None
    速度=输出/(解码/1000) if 是数(解码) and 解码>0 and 是数(输出) and 输出>0 else None
    落定=是数(消息)
    #调用按正文预算截断后装成一行
    调用=调用列表(状态.get('calls'))
    全部=() if 状态.get('calls') is None else tuple(
        统计调用.从原始(项) for 项 in 状态['calls'].values()
    )
    return 统计步骤(
        状态.get('turn'),
        状态.get('step'),
        开始 if 是数(开始) else None,
        状态.get('endTime') if 是数(状态.get('endTime')) else None,
        上下文,
        首延迟,
        模型,
        解码,
        速度,
        输出,
        状态.get('toolMs') if (状态.get('toolPairs') or 0)>0 else None,
        工具区间并(全部),
        排序工具(状态.get('tools')),
        调用,
        输出字符(调用),
        状态.get('retries') or 0,
        状态.get('toolErrors') or 0,
        状态.get('answer'),
        状态.get('answerBody'),
        状态.get('answerTruncated') is True,
        缓存读词数(状态.get('usage')),
        缓存写词数(状态.get('usage')),
        缓存命中率(状态.get('usage')),
        max(0,状态.get('endTime')-开始) if 是数(开始) and 是数(状态.get('endTime')) else None,
        (状态.get('toolOpen') or 0)+(状态.get('toolMissing') or 0),
        状态.get('ended') is not True,
        状态.get('interrupted') is True,
        状态.get('ended') is True and not 落定,
        状态.get('mark'),
        状态.get('prompt'),
        tuple(状态.get('images') or []),
        状态.get('closed') is True,
        状态.get('closeKind'),
    )


def 回退状态(匹配列:object)->dict|None:
    '窗口还留着的匹配按序重折。什么都折不了就没有状态'
    状态=None
    for 匹配 in 匹配列 or []:
        事件=匹配.get('event') if isinstance(匹配,dict) else None
        状态=折叠事件(状态,事件)
    return 状态
