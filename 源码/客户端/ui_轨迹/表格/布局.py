import json
import math

__all__=[
    '布局条目序','有限时间','时长秒','序列化源值','源块','图片块数',
    '详情内容','预览内容','挂用量','摘要调用','摘要结果','结果当文本',
    '详情结果','包围用户轮次','输入格详情',
]

def 布局条目序(条目):
    '初始系统提示排最前，其余按 seq'
    if 条目['kind']=='system' and 条目['change'].get('kind')=='initial':
        return float('-inf')
    return 条目['seq']

def 有限时间(时间):
    '可用作绝对时间的纪元毫秒，否则 None'
    if isinstance(时间,bool) or not isinstance(时间,(int,float)):
        return None
    if not math.isfinite(时间):
        return None
    return 时间

def 时长秒(较晚,较早):
    '两个纪元毫秒之差得到自身秒数；任一不可用则为 None'
    if 较早 is None or not isinstance(较晚,(int,float)) or isinstance(较晚,bool):
        return None
    if not math.isfinite(较晚) or not math.isfinite(较早):
        return None
    return max(0,(较晚-较早)/1000)

def 序列化源值(值):
    '缩进 JSON；空串退回 str'
    文本=json.dumps(值,indent=2,ensure_ascii=False)
    if 文本:
        return 文本
    return str(值)

def 源块(值):
    '把内容块或任意值转成轨迹源块'
    if not isinstance(值,dict):
        return {'type':'unknown','content':序列化源值(值)}
    类型=值['type'] if isinstance(值.get('type'),str) else 'unknown'
    if isinstance(值.get('text'),str):
        return {'type':'thinking' if 类型=='reasoning' else 类型,'content':值['text']}
    附件=值.get('attachment')
    if 类型 in ('image','file') and isinstance(附件,dict) and isinstance(附件.get('attachmentId'),str):
        块={'type':类型,'content':序列化源值(值)}
        if 类型=='image':
            块['attachment']=附件
        else:
            块['file']=附件
        return 块
    return {'type':类型,'content':序列化源值(值)}

def 图片块数(内容):
    '内容里的图片块个数'
    return sum(1 for 块 in 内容 if isinstance(块,dict) and 块.get('type')=='image')

def 详情内容(内容):
    '拼接 type=text 的 text'
    段=[]
    for 块 in 内容:
        if isinstance(块,dict) and 块.get('type')=='text' and isinstance(块.get('text'),str):
            段.append(块['text'])
    return '\n'.join(段)

def 预览内容(内容):
    '首段 text 或 None'
    for 块 in 内容:
        if isinstance(块,dict) and 块.get('type')=='text' and isinstance(块.get('text'),str):
            return 块['text']
    return None

def 挂用量(格,用量):
    '有提供方用量时拷到 Message 单元格'
    if not isinstance(用量,dict):
        return
    if 'inputTokens' in 用量 and 用量['inputTokens'] is not None:
        格['input']=用量['inputTokens']
    if 'cacheReadTokens' in 用量 and 用量['cacheReadTokens'] is not None:
        格['cacheRead']=用量['cacheReadTokens']
    if 'cacheWriteTokens' in 用量 and 用量['cacheWriteTokens'] is not None:
        格['cacheWrite']=用量['cacheWriteTokens']
    if 'outputTokens' in 用量 and 用量['outputTokens'] is not None:
        格['output']=用量['outputTokens']
    if 'reasoningTokens' in 用量 and 用量['reasoningTokens'] is not None:
        格['think']=用量['reasoningTokens']

def 摘要调用(名称,参数原文):
    '名作 text，非空参数作预览'
    结果={'toolName':名称,'text':名称}
    if 参数原文!='':
        结果['previewMarkdown']=参数原文
    return 结果

def 摘要结果(节点):
    '错误码或首段文本或无输出'
    if 节点.get('isError'):
        错误=节点.get('error')
        码=错误.get('code') if isinstance(错误,dict) else None
        return {'result':码 if 码 is not None else 'error'}
    for 块 in 节点.get('content') or []:
        if isinstance(块,dict) and 块.get('type')=='text' and isinstance(块.get('text'),str) and 块['text']!='':
            return {'result':'','resultPreviewMarkdown':块['text']}
    图片=图片块数(节点.get('content') or [])
    if 图片>0:
        return {'result':'图片 ×'+str(图片)}
    return {'result':'无输出'}

def 结果当文本(结果):
    'result → text，预览 Markdown 原样'
    文本={'text':'' if 结果 is None else 结果.get('result') or ''}
    if 结果 is not None and 结果.get('resultPreviewMarkdown') is not None:
        文本['previewMarkdown']=结果['resultPreviewMarkdown']
    return 文本

def 详情结果(节点):
    '错误名:码，或文本块，或 JSON'
    if 节点.get('isError'):
        错误=节点.get('error')
        if not isinstance(错误,dict):
            return 'error'
        return str(错误.get('name'))+': '+str(错误.get('code'))
    段=[]
    for 块 in 节点.get('content') or []:
        if isinstance(块,dict) and 块.get('type')=='text' and isinstance(块.get('text'),str):
            段.append(块['text'])
    文本='\n'.join(段)
    if 文本!='':
        return 文本
    图片=图片块数(节点.get('content') or [])
    if 图片>0:
        return '图片 ×'+str(图片)
    内容=节点.get('content') or []
    if len(内容)==0 or all(isinstance(块,dict) and 块.get('type')=='text' and (not isinstance(块.get('text'),str) or 块.get('text')=='') for 块 in 内容):
        return '无输出'
    return json.dumps(内容,indent=2,ensure_ascii=False)

def 包围用户轮次(后续助手,流式,最近助手轮):
    '下一助手轮，否则 partial，否则最后助手+1 或 1'
    if 后续助手 is not None:
        return 后续助手['turn']
    if 流式 is not None:
        return 流式['turn']
    if 最近助手轮 is not None:
        return 最近助手轮+1
    return 1

def 输入格详情(节点):
    '用户/转向/上下文共用字段；工具增减和附件另有摘要'
    #全是工具增减时写成一句摘要，多项再把名单放进详情
    内容=节点.get('content') or []
    if 节点.get('kind')=='context' and len(内容)>0 and all(isinstance(块,dict) and 块.get('type') in ('tool-addition','tool-removal') for 块 in 内容):
        新增=[块['toolName'] for 块 in 内容 if 块.get('type')=='tool-addition']
        移除=[块['toolName'] for 块 in 内容 if 块.get('type')=='tool-removal']
        单个=内容[0] if len(内容)==1 else None
        if len(新增)>0 and len(移除)>0:
            摘要='新增 '+str(len(新增))+' 个，移除 '+str(len(移除))+' 个'
        elif len(新增)>0:
            摘要='新增 '+str(len(新增))+' 个'
        else:
            摘要='移除 '+str(len(移除))+' 个'
        if 单个 is not None:
            if 单个.get('type')=='tool-addition':
                文本='已添加工具：'+str(单个.get('toolName') or '')
            else:
                文本='已移除工具：'+str(单个.get('toolName') or '')
        else:
            文本='工具已更新 · '+摘要
        结果={
            'text':文本,
            'sourceSeq':节点['seq'],
            'sourceBlocks':[{'type':块.get('type'),'content':块.get('toolName')} for 块 in 内容],
            'timeSeconds':0,
            'startedAt':有限时间(节点.get('time')),
        }
        if 单个 is None:
            行=[]
            if len(新增)>0:
                行.append('新增：'+', '.join(str(名) for 名 in 新增))
            if len(移除)>0:
                行.append('移除：'+', '.join(str(名) for 名 in 移除))
            结果['inputDetail']='\n'.join(行)
        return 结果
    #其余按文本预览，并数上图片和文件
    预览=预览内容(内容)
    图片=图片块数(内容)
    文件=sum(1 for 块 in 内容 if isinstance(块,dict) and 块.get('type')=='file')
    附件=[]
    if 图片>0:
        附件.append('图片 ×'+str(图片))
    if 文件>0:
        附件.append('文件 ×'+str(文件))
    结果={
        'text':' · '.join(附件),
        'sourceSeq':节点['seq'],
        'messageSource':节点.get('source'),
        'inputDetail':详情内容(内容),
        'sourceBlocks':[源块(块) for 块 in 内容],
        'timeSeconds':0,
        'startedAt':有限时间(节点.get('time')),
    }
    if isinstance(预览,str) and 预览!='':
        结果['previewMarkdown']=预览#空串不当预览
    return 结果
