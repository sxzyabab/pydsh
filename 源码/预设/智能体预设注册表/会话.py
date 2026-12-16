"""会话日志记录这场会话实际跑的预设。
模型可见的更换必须记入日志，重建只看 agentPreset 投影，不看会话头。
"""
__all__=['智能体预设投影定义']

def 初始化预设投影(头):
    '从会话头取出创建时的预设标识，没有就是空的'
    if 'agentPreset' in 头:
        return 头['agentPreset']
    return None

def 应用预设投影(状态,事件):
    '选中事件推进当前预设，其余事件保持'
    if 事件['type']=='agent-preset/selected':
        return 事件['data']['agentPreset']
    return 状态

def 校验预设状态(状态):
    '投影状态只能是预设标识字符串或空'
    if 状态 is None or isinstance(状态,str):
        return 状态
    raise TypeError('智能体预设投影的状态必须是字符串或空')

def 视图预设投影(状态):
    '主机状态原样作为可见视图'
    return 状态

智能体预设投影定义={
    'key':'agentPreset',
    'stateSchema':校验预设状态,
    'init':初始化预设投影,
    'apply':应用预设投影,
    'wire':{'viewSchema':校验预设状态,'view':视图预设投影},
    'stateVersion':1,
}
