'持久模型选择意图与请求使用投影'
__all__=['安装模型选择投影']

def 选择相同(选择一,选择二):
    '两条模型选择是否相同。二者为 dict 或 None'
    if 选择一 is 选择二:#包括双方都是 None
        return True
    if 选择一 is None or 选择二 is None:
        return False
    左力度=选择一['reasoningEffort'] if 'reasoningEffort' in 选择一 else None
    右力度=选择二['reasoningEffort'] if 'reasoningEffort' in 选择二 else None
    return 选择一['provider']==选择二['provider'] and 选择一['model']==选择二['model'] and 左力度==右力度

def 应用模型选择投影(状态,事件):
    '按事件推进 durable modelSelection。用户选择写入 pending；请求头写下 lastUsed，并在与 pending 相同时清掉它。状态与事件为 dict'
    种类=事件['type']
    if 种类=='model/selection':
        数据=事件['data']
        待定=状态['pending'] if 'pending' in 状态 else None
        if 选择相同(待定,数据):
            return 状态
        return {'lastUsed':状态['lastUsed'] if 'lastUsed' in 状态 else None,'pending':数据}
    if 种类!='request/header':
        return 状态
    头=事件['data']['header']
    配置=头['config']
    最近使用={'provider':配置['provider'],'model':配置['model']}
    if 'reasoningEffort' in 配置 and 配置['reasoningEffort'] is not None:
        最近使用['reasoningEffort']=str(配置['reasoningEffort'])
    待定=状态['pending'] if 'pending' in 状态 else None
    待定=None if 选择相同(待定,最近使用) else 待定
    上次使用=状态['lastUsed'] if 'lastUsed' in 状态 else None
    原待定=状态['pending'] if 'pending' in 状态 else None
    if 选择相同(上次使用,最近使用) and 待定 is 原待定:
        return 状态
    return {'lastUsed':最近使用,'pending':待定}

def 初值模型选择():
    '投影初值'
    return {'lastUsed':None,'pending':None}

def 视图模型选择(状态):
    '线上视图：next 回退 pending 否则 lastUsed。状态为 dict'
    待定=状态['pending'] if 'pending' in 状态 else None
    上次使用=状态['lastUsed'] if 'lastUsed' in 状态 else None
    return {'lastUsed':上次使用,'next':待定 if 待定 is not None else 上次使用}

def 安装模型选择投影(上下文):
    '在 sessionProjections 注册 modelSelection 列'
    上下文.sessionProjections.登记({
        'key':'modelSelection',
        'init':初值模型选择,
        'apply':应用模型选择投影,
        'wire':{'view':视图模型选择},
        'stateVersion':2,
    })
