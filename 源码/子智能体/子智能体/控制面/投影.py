from ..异常 import 子智能体描述符错误
from ..描述符.描述符 import 还原子智能体描述符

def 计时初始():
    '计时折叠初始状态'
    return {'descriptorSeen':False,'settledMs':0}

def 计时应用(状态,事件):
    '围绕子体自身耐久描述符折叠回合边界。状态与事件为 dict'
    类型=事件['type'] if 'type' in 事件 else None
    时刻=事件['time'] if 'time' in 事件 else None
    #描述符前的回合起点先挂起，描述符到达后再接上
    if 类型=='turn/start':
        if 'descriptorSeen' in 状态 and 状态['descriptorSeen']:
            下一=dict(状态)
            下一['active']={'since':时刻,'through':时刻}
            return 下一
        下一=dict(状态)
        下一['pendingTurnStart']=时刻
        return 下一
    if 类型=='subagent/descriptor':
        活动起点=None
        if 'active' in 状态 and 状态['active'] is not None:
            活动=状态['active']
            活动起点=活动['since'] if 'since' in 活动 else None
        elif 'pendingTurnStart' in 状态:
            活动起点=状态['pendingTurnStart']
        下一={'descriptorSeen':True,'settledMs':0}
        if 活动起点 is not None:
            下一['active']={'since':活动起点,'through':时刻}
        return 下一
    #描述符之后的 turn/end 才把时长折进 settledMs
    if 类型=='turn/end':
        if 'descriptorSeen' not in 状态 or not 状态['descriptorSeen']:
            if 'pendingTurnStart' not in 状态:
                return 状态
            下一=dict(状态)
            下一.pop('pendingTurnStart',None)
            return 下一
        if 'active' not in 状态 or 状态['active'] is None:
            return 状态
        活动=状态['active']
        下一={字段名:字段值 for 字段名,字段值 in 状态.items() if 字段名!='active'}
        结算毫秒=状态['settledMs'] if 'settledMs' in 状态 else 0
        下一['settledMs']=结算毫秒+max(0,时刻-活动['since'])
        return 下一
    #其它事件只推动开放区间的截止
    if 'active' not in 状态 or 状态['active'] is None:
        return 状态
    下一=dict(状态)
    下一['active']=dict(状态['active'])
    下一['active']['through']=时刻
    return 下一

def 计时视图(状态):
    '计时投影公开视图。状态为 dict。省略无开放区间的 active 键'
    结算毫秒=状态['settledMs'] if 'settledMs' in 状态 else 0
    视图={'settledMs':结算毫秒}
    if 'active' in 状态 and 状态['active'] is not None:
        视图['active']=状态['active']
    return 视图

子智能体计时投影定义={
    'key':'subagentTiming',
    'schema':None,#Python 侧不做 zod 校验
    'init':计时初始,
    'apply':计时应用,
    'view':计时视图,
    'stateVersion':2,
}

def 描述符身份(事件):
    '解释一条 subagent/descriptor 事件的身份；载荷不可信时无值。事件为 dict'
    try:
        描述符=还原子智能体描述符([事件])
    except 子智能体描述符错误:
        描述符=None
    if 描述符 is None:
        return None
    序号=事件['seq'] if 'seq' in 事件 else None
    if 'mode' in 描述符 and 描述符['mode']=='one-shot':
        身份={'mode':'one-shot','seq':序号}
        if 'label' in 描述符:
            身份['label']=描述符['label']
        return 身份
    return {'mode':'continuable','label':描述符['label'],'seq':序号}

def 身份初始():
    '身份折叠初始状态'
    return {}

def 身份应用(状态,事件):
    '从 subagent/descriptor 事件后写折叠耐久模式/标签身份。状态与事件为 dict'
    if 'type' not in 事件 or 事件['type']!='subagent/descriptor':
        return 状态
    身份=描述符身份(事件)
    if 身份 is None:
        return {}
    return {'identity':身份}

def 身份视图(状态):
    '无身份则 None。状态为 dict'
    if 'identity' in 状态:
        return 状态['identity']
    return None

子智能体身份投影定义={
    'key':'subagent',
    'schema':None,#Python 侧不做 zod 校验
    'init':身份初始,
    'apply':身份应用,
    'view':身份视图,
    'stateVersion':2,
}
