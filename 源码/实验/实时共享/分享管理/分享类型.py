'所有者页读到的分享记录，收成这一页能呈现的字段'
from __future__ import annotations
__all__=['读访问','读能力组']

def 读访问(原文:object)->dict|None:
    '收成 open 或 selected，以及两边的人数。旧记录没有'
    if not isinstance(原文,dict):
        return None
    模式=原文.get('mode')
    if 模式 not in ('open','selected'):
        return None
    选中=原文.get('selected')
    部署=原文.get('deploymentAllowedSubjectIds')
    if not isinstance(选中,list) or not isinstance(部署,list):
        return None
    return {'mode':模式,'selectedCount':len(选中),'deploymentCount':len(部署)}

def 读端点列表(原文:object)->list|None:
    '必须整列都是字符串'
    if not isinstance(原文,list):
        return None
    端点=[]
    for 一项 in 原文:
        if not isinstance(一项,str):
            return None
        端点.append(一项)
    return 端点

def 读一个能力组(原文:object)->dict|None:
    '插件名加上可读、可写两列。缺一列就整组不算'
    if not isinstance(原文,dict):
        return None
    插件=原文.get('plugin')
    if not isinstance(插件,str) or 插件=='':
        return None
    可读=读端点列表(原文.get('readable'))
    可写=读端点列表(原文.get('writable'))
    if 可读 is None or 可写 is None:
        return None
    return {'plugin':插件,'readable':可读,'writable':可写}

def 读能力组(原文:object)->list:
    '读不懂的项丢掉。顺序跟宿主报的一样'
    if not isinstance(原文,list):
        return []
    能力组=[]
    for 一项 in 原文:
        一个=读一个能力组(一项)
        if 一个 is not None:
            能力组.append(一个)
    return 能力组
