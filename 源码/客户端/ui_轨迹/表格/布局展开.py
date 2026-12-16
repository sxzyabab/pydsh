import json
import math
from ..支撑.轨迹记录 import 格式化已用秒数#组墙钟标签
from .布局 import 布局条目序,摘要调用,摘要结果,挂用量,结果当文本,时长秒,有限时间,源块,详情结果#展开积木

__all__=['展开助手','展开子调用','带子调用','格式化组时长','转轮次模型','首格下标','组成布局条目','收束布局']

def 展开助手(节点,起始下标,上一绝对,结果表,开始表,调用表,流式=False,计时=None):
    '展开助手块并挂用量'
    if 流式 and len(节点.get('blocks') or [])==0:
        return []
    输出=[]
    下标=起始下标-1
    用量=节点.get('usage')
    实际计时=计时 if 计时 is not None else 节点.get('timing')
    记录起点=有限时间(None if not isinstance(实际计时,dict) else 实际计时.get('stepStartTime'))
    if 流式:
        消息时长=None
        节点绝对=None
    else:
        消息时长=时长秒(节点.get('time'),记录起点 if 记录起点 is not None else 上一绝对)
        节点绝对=有限时间(节点.get('time'))
    消息段=[]
    思考段=[]
    for 块 in 节点.get('blocks') or []:
        if not isinstance(块,dict):
            continue
        if 块.get('kind')=='text' and (not 流式 or 块.get('text')!=''):
            消息段.append(块.get('text') or '')
        if 块.get('kind')=='reasoning' and (not 流式 or 块.get('text')!=''):
            思考段.append(块.get('text') or '')
    #没有正文时，摘要写成仅工具调用或图片计数
    消息文本='\n\n'.join(消息段)
    思考文本='\n\n'.join(思考段)
    if 消息文本!='' or 思考文本!='':
        摘要=''
    else:
        工具表={}
        for 块 in 节点.get('blocks') or []:
            if isinstance(块,dict) and 块.get('kind')=='tool-call':
                工具表[块.get('name')]=工具表.get(块.get('name'),0)+1
        if len(工具表)>0:
            摘要='仅工具调用'
        else:
            图片=sum(1 for 块 in 节点.get('blocks') or [] if isinstance(块,dict) and 块.get('kind')=='image')
            摘要='图片 ×'+str(图片) if 图片>0 else ''
    消息={
        'index':下标+1,
        'recordId':'assistant\u0000'+str(节点['turn'])+'\u0000'+str(节点['step']),
        'kind':'message',
        'sourceSeq':节点.get('seq'),
        'text':摘要,
        'sourceBlocks':[],
        'timeSeconds':消息时长,
        'startedAt':记录起点,
    }
    下标=消息['index']
    if 消息文本!='':
        消息['previewMarkdown']=消息文本
        消息['outputDetail']=消息文本
    elif 思考文本!='':
        消息['previewMarkdown']=思考文本
    if 思考文本!='':
        消息['thinkingDetail']=思考文本
    if 节点.get('interrupted'):
        消息['isError']=True
    for 块 in 节点.get('blocks') or []:
        if not isinstance(块,dict):
            消息['sourceBlocks'].append(源块(块))
            continue
        种类=块.get('kind')
        if 种类=='text':
            消息['sourceBlocks'].append({'type':'text','content':块.get('text') or ''})
        elif 种类=='reasoning':
            消息['sourceBlocks'].append({'type':'thinking','content':块.get('text') or ''})
        elif 种类=='tool-call':
            消息['sourceBlocks'].append({
                'type':'tool-call',
                'content':块.get('argsRaw') or '',
                'callId':块.get('callId'),
                'toolName':块.get('name'),
            })
        elif 种类=='image':
            消息['sourceBlocks'].append(源块({'type':'image','attachment':块.get('attachment')}))
        else:
            消息['sourceBlocks'].append(源块(块.get('block')))
    挂用量(消息,用量 if isinstance(用量,dict) else None)
    输出令牌=None
    if isinstance(用量,dict) and isinstance(用量.get('outputTokens'),(int,float)) and not isinstance(用量.get('outputTokens'),bool) and math.isfinite(用量['outputTokens']):
        输出令牌=用量['outputTokens']
    消息['assistantMetrics']={
        'timingRecorded':实际计时 is not None,
        'stepStartTime':None if not isinstance(实际计时,dict) else 实际计时.get('stepStartTime'),
        'firstTokenTime':None if not isinstance(实际计时,dict) else 实际计时.get('firstTokenTime'),
        'completedTime':None if 流式 else 有限时间(节点.get('time')),
        'usageProvided':用量 is not None,
        'outputTokens':输出令牌,
    }
    输出.append({'absTime':节点绝对,'cell':消息})
    #每个工具调用再接一格，有结果就挂上输出
    for 块 in 节点.get('blocks') or []:
        if not isinstance(块,dict) or 块.get('kind')!='tool-call':
            continue
        结果=结果表.get(块.get('callId'))
        if 流式 or 结果 is None:
            工具时长=None
        else:
            工具时长=时长秒(结果.get('time'),结果.get('callTime'))
        调用绝对=有限时间(开始表.get(块.get('callId')))
        调用=调用表.get(块.get('callId'))
        预览=None if 结果 is None else 摘要结果(结果)
        格={
            'index':下标+1,
            'kind':'tool',
            'callId':块.get('callId'),
            'timeSeconds':工具时长,
            'startedAt':调用绝对,
        }
        下标=格['index']
        格.update(摘要调用(块.get('name') or '',块.get('argsRaw') or ''))
        格['inputDetail']=块.get('argsRaw')
        if 结果 is not None:
            格['outputDetail']=详情结果(结果)
            格['outputBlocks']=[源块(项) for 项 in 结果.get('content') or []]
            格.update(预览 or {})
            格['isError']=结果.get('isError')
        已铺={'absTime':调用绝对,'toolName':块.get('name'),'callId':块.get('callId'),'cell':格}
        if 调用 is not None:
            已铺['subCalls']=调用.get('subCalls')
        输出.append(已铺)
    return 输出

def 展开子调用(子调用列表,起始下标):
    '一次父调用的子分派格。运行中没有时长'
    if not 子调用列表:
        return []
    输出=[]
    下标=起始下标
    #准备中的子调用先跳过；已结算的带上输出和时长
    for 子 in 子调用列表:
        if not isinstance(子,dict):
            continue
        if 'kind' not in 子 and 子.get('phase')=='preparing':
            continue
        已结算='kind' in 子
        预览=摘要结果(子) if 已结算 else None
        if 已结算:
            绝对=有限时间(子.get('callTime') if 子.get('callTime') is not None else 子.get('time'))
            工具名=None if not isinstance(子.get('call'),dict) else 子['call'].get('name')
            if 工具名 is None:
                工具名=子.get('callId')
        else:
            绝对=有限时间(子.get('time'))
            工具名=子.get('name')
        格={'index':下标+1,'kind':'subtool','callId':子.get('callId')}
        下标=格['index']
        if 已结算:
            调用=子.get('call')
            if isinstance(调用,dict):
                格.update(摘要调用(调用.get('name') or '',调用.get('argsRaw') or ''))
                格['inputDetail']=调用.get('argsRaw')
            else:
                格.update(结果当文本(预览))
            格['outputDetail']=详情结果(子)
            格['outputBlocks']=[源块(项) for 项 in 子.get('content') or []]
            if 预览 is not None:
                格.update(预览)
            格['isError']=子.get('isError')
            格['timeSeconds']=时长秒(子.get('time'),子.get('callTime'))
            格['startedAt']=有限时间(子.get('callTime'))
        else:
            格.update(摘要调用(子.get('name') or '',子.get('argsRaw') or ''))
            格['inputDetail']=子.get('argsRaw')
            格['timeSeconds']=None
            格['startedAt']=有限时间(子.get('time'))
        已铺={'absTime':绝对,'toolName':工具名,'callId':子.get('callId'),'cell':格}
        输出.append(已铺)
        for 孩子 in 展开子调用(子.get('subCalls'),下标):
            输出.append(孩子)
            下标=孩子['cell']['index']
    return 输出

def 带子调用(已铺列表):
    '把每个工具格的嵌套子调用插到它后面并重排下标'
    if not any(isinstance(项.get('subCalls'),list) and len(项['subCalls'])>0 for 项 in 已铺列表):
        return 已铺列表
    输出=[]
    下标=已铺列表[0]['cell']['index']-1 if len(已铺列表)>0 else 0
    for 已铺 in 已铺列表:
        格=dict(已铺['cell'])
        下标+=1
        格['index']=下标
        拷贝=dict(已铺)
        拷贝['cell']=格
        输出.append(拷贝)
        for 子 in 展开子调用(已铺.get('subCalls'),下标):
            输出.append(子)
            下标=子['cell']['index']
    return 输出

def 格式化组时长(秒):
    '组墙钟。非有限则不写'
    if not isinstance(秒,(int,float)) or isinstance(秒,bool) or not math.isfinite(秒):
        return None
    return 格式化已用秒数(秒)

def 转轮次模型(回合号,桶):
    '组转模型并挂墙钟与工具直方图'
    #墙钟取组内绝对时间的跨度，工具名按次数收成直方图
    组列表=[]
    for 组 in 桶['groups']:
        部分=[]
        时刻=[]
        for 已铺 in 组['laid']:
            if 已铺.get('absTime') is None or not isinstance(已铺['absTime'],(int,float)) or not math.isfinite(已铺['absTime']):
                continue
            时刻.append(已铺['absTime'])
            格=已铺['cell']
            if 格.get('kind')=='tool' and 格.get('timeSeconds') is not None and isinstance(格['timeSeconds'],(int,float)) and math.isfinite(格['timeSeconds']):
                时刻.append(已铺['absTime']+格['timeSeconds']*1000)
        if len(时刻)>=2:
            跨度=格式化组时长((max(时刻)-min(时刻))/1000)
            if 跨度 is not None:
                部分.append(跨度)
        elif len(时刻)==1:
            自身秒=None
            for 已铺 in 组['laid']:
                if 已铺.get('absTime')==时刻[0]:
                    自身秒=已铺['cell'].get('timeSeconds')
                    break
            if 自身秒 is not None:
                跨度=格式化组时长(自身秒)
                if 跨度 is not None:
                    部分.append(跨度)
        工具表={}
        for 已铺 in 组['laid']:
            if 已铺.get('toolName') is None or 已铺['cell'].get('kind')!='tool':
                continue
            工具表[已铺['toolName']]=工具表.get(已铺['toolName'],0)+1
        for 名称,次数 in 工具表.items():
            部分.append(名称+'×'+str(次数) if 次数>1 else 名称)
        模型={'title':组['title'],'cells':[项['cell'] for 项 in 组['laid']]}
        if len(部分)>0:
            模型['description']=' '.join(部分)
        组列表.append(模型)
    return {'turn':回合号,'groups':组列表}

def 首格下标(轮次):
    '用折叠时单调分配的单元格下标'
    下标=[]
    for 组 in 轮次['groups']:
        for 格 in 组['cells']:
            下标.append(格['index'])
    if len(下标)==0:
        return float('inf')
    return min(下标)

def 组成布局条目(输入,节点列表,流式,运行中,请求列表):
    '把系统提示、节点、压缩与请求合成按锚点排序的条目'
    #已经有助手步、流式或运行中调用的步，不再单独铺请求行
    已代表=set()
    for 节点 in 节点列表:
        if isinstance(节点,dict) and 节点.get('kind')=='assistant' and 节点.get('step',0)>0:
            已代表.add(str(节点['turn'])+'\u0000'+str(节点['step']))
    if isinstance(流式,dict) and 流式.get('step',0)>0:
        已代表.add(str(流式['turn'])+'\u0000'+str(流式['step']))
    for 调用 in 运行中:
        if isinstance(调用,dict) and 调用.get('step',0)>0:
            已代表.add(str(调用['turn'])+'\u0000'+str(调用['step']))
    #系统提示、节点、压缩、提示变更，以及没被代表的助手请求，按锚点排
    条目=[]
    for 提示 in 输入.get('systemPrompts') or []:
        if not isinstance(提示,dict):
            continue
        条目.append({
            'kind':'system',
            'seq':提示.get('seq'),
            'systemPrompt':提示.get('text'),
            'change':{
                'seq':提示.get('seq'),
                'time':提示.get('time'),
                'kind':'system' if 提示.get('update') else 'initial',
            },
        })
    for 节点下标,节点 in enumerate(节点列表):
        条目.append({'kind':'node','seq':节点.get('seq') if isinstance(节点,dict) else 0,'node':节点,'nodeIndex':节点下标})
    for 请求 in 请求列表:
        if isinstance(请求,dict) and 请求.get('purpose')=='compaction':
            条目.append({'kind':'compaction','seq':请求.get('startSeq'),'request':请求})
    for 请求 in 请求列表:
        if not isinstance(请求,dict) or 请求.get('purpose')!='assistant':
            continue
        if 请求.get('promptChange') is None or 请求.get('prompt') is None:
            continue
        条目.append({
            'kind':'system',
            'seq':请求['promptChange'].get('seq'),
            'request':请求,
            'change':请求['promptChange'],
        })
    for 请求 in 请求列表:
        if not isinstance(请求,dict) or 请求.get('purpose')!='assistant':
            continue
        if str(请求.get('turn'))+'\u0000'+str(请求.get('step')) in 已代表:
            continue
        条目.append({'kind':'request','seq':请求.get('startSeq'),'request':请求})
    条目.sort(key=布局条目序)
    return 条目

def 收束布局(轮次表,独立压缩,模式表):
    '合并序幕轮次，挂调用模式，按首格下标排出轮次'
    序幕=轮次表.get(0)
    if 序幕 is not None:
        del 轮次表[0]
        第一=轮次表.get(1)
        if 第一 is None:
            第一={'groups':[]}
        第一['groups']=序幕['groups']+第一['groups']
        轮次表[1]=第一
    if isinstance(模式表,dict):
        for 桶项 in list(轮次表.values())+独立压缩:
            for 组 in 桶项['groups']:
                for 已铺 in 组['laid']:
                    if 已铺.get('callId') is None:
                        continue
                    模式=模式表.get(已铺['callId'])
                    if 模式 is not None:
                        已铺['cell']['schemaDetail']=json.dumps(模式,indent=2,ensure_ascii=False)
    结果=[]
    for 回合,桶项 in 轮次表.items():
        结果.append(转轮次模型(回合,桶项))
    for 桶项 in 独立压缩:
        结果.append(转轮次模型(None,桶项))
    结果.sort(key=首格下标)
    return 结果
