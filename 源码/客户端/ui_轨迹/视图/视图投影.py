__all__=['含调用','最后格下标','时间线块','请求用量','加用量']

def 含调用(调用列表,调用标识):
    '根或子调用里有没有这个标识'
    for 调用 in 调用列表 or []:
        if not isinstance(调用,dict):
            continue
        if 调用.get('callId')==调用标识 or 含调用(调用.get('subCalls'),调用标识):
            return True
    return False

def 最后格下标(轮次列表):
    '布局里最大的单元格下标'
    最后=0
    for 轮次 in 轮次列表:
        for 组 in 轮次.get('groups') or []:
            for 格 in 组.get('cells') or []:
                最后=max(最后,格.get('index') or 0)
    return 最后

def 时间线块(块):
    '时间线不带正文，只留结构和调用身份'
    if not isinstance(块,dict):
        return {'kind':'other','block':None}
    种类=块.get('kind')
    if 种类=='text':
        return {'kind':'text','text':''}
    if 种类=='reasoning':
        return {'kind':'reasoning','text':''}
    if 种类=='image':
        return 块
    if 种类=='tool-call':
        return {'kind':'tool-call','callId':块.get('callId'),'name':块.get('name'),'argsRaw':''}
    return {'kind':'other','block':None}

def 请求用量(值):
    '提供方用量收成轨迹用量字段'
    if not isinstance(值,dict):
        return None
    用量={}
    if 值.get('inputTokens') is not None:
        用量['input']=值['inputTokens']
    if 值.get('cacheReadTokens') is not None:
        用量['cacheRead']=值['cacheReadTokens']
    if 值.get('cacheWriteTokens') is not None:
        用量['cacheWrite']=值['cacheWriteTokens']
    if 值.get('outputTokens') is not None:
        用量['output']=值['outputTokens']
    if 值.get('reasoningTokens') is not None:
        用量['reasoning']=值['reasoningTokens']
    if len(用量)==0 and 值.get('inputTokens') is None and 值.get('outputTokens') is None:
        return 用量 if any(键 in 值 for 键 in ('inputTokens','cacheReadTokens','cacheWriteTokens','outputTokens','reasoningTokens')) else None
    return 用量

def 加用量(合计,用量):
    '把一份请求用量加进累计'
    if 用量 is None:
        return 合计
    结果={}
    for 源,目标 in (('input','input'),('cacheRead','cacheRead'),('cacheWrite','cacheWrite'),('output','output'),('reasoning','reasoning')):
        左=None if not isinstance(合计,dict) else 合计.get(源)
        右=用量.get(源)
        if 左 is None and 右 is None:
            continue
        结果[目标]=(左 or 0)+(右 or 0)
    return 结果
