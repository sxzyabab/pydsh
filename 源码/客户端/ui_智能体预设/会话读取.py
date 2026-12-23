'从会话列表快照里读主视图会话与该会话记录的预设'
from __future__ import annotations
__all__=['主视图会话','会话预设']


def 主视图会话(会话表:dict)->dict|None:
    'retainedBy.mainView 大于零的第一份会话，没有返回 None。装配推进选择存储时用它，全包只有这一处主视图循环'
    for 会话 in 会话表.values():
        保留=会话.get('retainedBy')
        主视图次数=0
        if isinstance(保留,dict) and 保留.get('mainView') is not None:
            主视图次数=保留['mainView']
        if 主视图次数>0:
            return 会话
    return None


def 会话预设(会话:dict|None)->str:
    '会话投影 projectionValues 里的 agentPreset。只有字符串才算，其余返回空串'
    if 会话 is None:
        return ''
    投影=会话.get('projectionValues')
    if not isinstance(投影,dict):
        return ''
    预设标识=投影.get('agentPreset')
    if isinstance(预设标识,str):
        return 预设标识
    return ''
