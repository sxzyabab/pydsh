'轮次边界投影：从事件折叠出当前打开的回合与最后一步'
__all__=['轮次边界投影定义','轮次边界初态','轮次边界应用']

def 轮次边界初态(请求头=None):
    '空日志的轮次边界状态'
    return {
        'openTurnStartSeq':None,
        'lastStepStartSeq':None,
        'lastStepBoundary':None,
        'lastTurn':0,
    }

def 轮次边界应用(状态,事件):
    '按轮次与步骤边界事件折叠状态；无关事件返回同一引用'
    类型=事件['type']
    if 类型=='turn/start':
        下一=dict(状态)
        下一['openTurnStartSeq']=事件['seq']
        下一['lastTurn']=事件['data']['turn']
        return 下一
    if 类型=='turn/end':
        下一=dict(状态)
        下一['openTurnStartSeq']=None
        return 下一
    if 类型=='step/start':
        下一=dict(状态)
        下一['lastStepStartSeq']=事件['seq']
        下一['lastStepBoundary']={'kind':'start','seq':事件['seq']}
        return 下一
    if 类型=='step/end':
        下一=dict(状态)
        下一['lastStepBoundary']={'kind':'end','seq':事件['seq']}
        return 下一
    return 状态

轮次边界投影定义={
    'key':'turnBoundary',
    'stateVersion':2,
    'init':轮次边界初态,
    'apply':轮次边界应用,
}
