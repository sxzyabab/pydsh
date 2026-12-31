'提示改写与钩子输入输出之间的值工具'
from __future__ import annotations
lazy import json
lazy from ...基础设施.通用工具 import 是否有限数
lazy from .值 import 值工具

__all__=[
    '人的消息','换内容','改写提示文本','附上上下文','收下提示提交','折助手',
    '紧凑','json值','读取键','严格同','模组代答','断言正数',
]

缺席=sentinel('缺席')#区分「键不在」和 None

def 断言正数(字段:str,数值:object):
    '时限必须是正的毫秒，列数和行数必须是正数'
    if not 是否有限数(数值) or 数值<=0:
        if str(字段).endswith('Ms'):
            raise ValueError('claude-code-mods：'+字段+'必须是正的毫秒数')
        raise ValueError('claude-code-mods：'+字段+'必须是正数')

def 块文本(块们:list|tuple)->str:
    '把内容块里的文本接起来'
    段=[]
    for 内容块 in 块们:
        if isinstance(内容块,dict) and 内容块.get('type')=='text':
            段.append(内容块['text'] if isinstance(内容块.get('text'),str) else '')
    return ''.join(段)

def 人的消息(已认领:list|tuple)->list:
    '一批领取里，人自己打的那些。注入的上下文不算提示'
    结果=[]
    for 消息 in 已认领:
        来源=消息.get('source') if isinstance(消息,dict) else None
        if isinstance(来源,dict) and 来源.get('kind')=='user':
            结果.append(消息)
    return 结果

def 换内容(消息:dict,内容:list)->dict:
    '复制一条消息并换掉内容块，不改原来那条'
    下一份=dict(消息)
    下一份['content']=内容
    return 下一份

def 改写提示文本(提示:list,文本:str)->list:
    '用一段新文本换掉人的消息里的文本块。第一块文本承接它，其余文本块去掉，非文本块留在原处。一段文本都没有时，接到第一条消息后面'
    放置={'已放':False}#写在闭包里，后面的消息能看见已经放过
    改过=[]
    for 消息 in 提示:
        内容=消息['content'] if isinstance(消息.get('content'),(list,tuple)) else []
        if not any(isinstance(内容块,dict) and 内容块.get('type')=='text' for 内容块 in 内容):
            改过.append(消息)
            continue
        新内容=[]
        for 内容块 in 内容:
            if not isinstance(内容块,dict) or 内容块.get('type')!='text':
                新内容.append(内容块)
            elif not 放置['已放']:
                放置['已放']=True
                新内容.append({'type':'text','text':文本})
        改过.append(换内容(消息,新内容))
    if len(改过)==0:
        return 改过
    if 放置['已放'] or len(文本)==0:
        return 改过
    首=改过[0]
    首内容=list(首['content'] if isinstance(首.get('content'),(list,tuple)) else [])
    首内容.append({'type':'text','text':文本})
    return [换内容(首,首内容)]+改过[1:]

def 附上上下文(提示:list,上下文块:list)->list:
    '钩子附上的上下文，按原样接在人的最后一条消息后面'
    if len(提示)==0:
        return list(提示)
    末=提示[-1]
    块们=[{'type':'text','text':上下文字} for 上下文字 in 上下文块]
    末内容=list(末['content'] if isinstance(末.get('content'),(list,tuple)) else [])
    return list(提示[:-1])+[换内容(末,末内容+块们)]

def 收下提示提交(结果:object,原文:str)->dict:
    '只留下模组可以设的字段，并且各自符合声明的类型'
    if isinstance(结果,dict) and isinstance(结果.get('drop'),str):
        return {'drop':结果['drop']}
    上下文块=[]
    if isinstance(结果,dict) and isinstance(结果.get('context'),(list,tuple)):
        上下文块=[行 for 行 in 结果['context'] if isinstance(行,str)]
    文本=原文
    if isinstance(结果,dict) and isinstance(结果.get('text'),str):
        文本=结果['text']
    出来={'text':文本}
    if len(上下文块)>0:
        出来['context']=上下文块
    return 出来

def 折助手(回合记录:dict,数据:object):
    '把一条已提交的助手消息折进这一回合的回答和用量'
    消息体=数据.get('message') if isinstance(数据,dict) else None
    内容=消息体.get('content') if isinstance(消息体,dict) else []
    回合记录['answer']=块文本(内容 if isinstance(内容,(list,tuple)) else [])
    用量源=数据.get('usage') if isinstance(数据,dict) else None
    if not isinstance(用量源,dict):
        return
    来源=消息体.get('source') if isinstance(消息体,dict) else None
    模型=来源.get('model') if isinstance(来源,dict) else None
    用量=回合记录.get('usage')
    if not isinstance(用量,dict):
        用量={
            'input_tokens':0,
            'output_tokens':0,
            'cache_read_input_tokens':0,
            'cache_creation_input_tokens':0,
            'model':模型,
        }
    用量['input_tokens']+=用量源.get('inputTokens') or 0
    用量['output_tokens']+=用量源.get('outputTokens') or 0
    读缓存=用量源.get('cacheReadTokens')
    写缓存=用量源.get('cacheWriteTokens')
    用量['cache_read_input_tokens']+=0 if 读缓存 is None else 读缓存
    用量['cache_creation_input_tokens']+=0 if 写缓存 is None else 写缓存
    用量['model']=模型#以最后一条为准
    回合记录['usage']=用量

def 紧凑(值:object)->str:
    '对照用的 JSON。两边用同一种写法，才能看出钩子有没有改参数'
    return json.dumps(值,ensure_ascii=False,separators=(',',':'))

def json值(值:object)->object|None:
    '能无损带走的 JSON。带不走则 None'
    文本=值工具.编码json(值)
    if not isinstance(文本,str):
        return None
    return json.loads(文本)

def 读取键(对象:object,键:str)->object:
    '键不在时返回缺席，不把 None 当成没给'
    if isinstance(对象,dict) and 键 in 对象:
        return 对象[键]
    return 缺席

def 严格同(甲:object,乙:object)->bool:
    '对齐 ===：字符串按值，对象按身份，缺席只和缺席相同'
    if 甲 is 乙:
        return True
    if 甲 is 缺席 or 乙 is 缺席:
        return False
    if isinstance(甲,bool) or isinstance(乙,bool):
        return type(甲) is bool and type(乙) is bool and 甲==乙
    if isinstance(甲,str) and isinstance(乙,str):
        return 甲==乙
    if isinstance(甲,(int,float)) and isinstance(乙,(int,float)):
        return type(甲) is type(乙) and 甲==乙
    return False

def 模组代答(文本:object,码:str,呈现:object=None)->dict:
    '用模组的文本代替工具自己的结果，形状是失败'
    if 呈现 is None:
        呈现=文本 if isinstance(文本,str) else ''
    名字='ModDenied' if 码=='MOD_DENIED' else 'ModAnswered'
    return {
        'isError':True,
        'error':{'message':文本,'info':{'name':名字,'code':码}},
        'content':[{'type':'text','text':呈现 if isinstance(呈现,str) else ''}],
    }
