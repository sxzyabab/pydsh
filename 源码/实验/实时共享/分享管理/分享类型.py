'所有者页读到的分享记录，收成这一页能呈现的字段'
from __future__ import annotations
__all__=['分享类型工具']


class 分享类型工具:
    '所有者页分享记录的访问与能力组读取'
    @staticmethod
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

    @staticmethod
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

    @staticmethod
    def 读能力组(原文:object)->list:
        '读不懂的项丢掉。顺序跟宿主报的一样'
        if not isinstance(原文,list):
            return []
        能力组=[]
        for 一项 in 原文:
            if not isinstance(一项,dict):
                continue
            插件=一项.get('plugin')
            if not isinstance(插件,str) or 插件=='':
                continue
            可读=分享类型工具.读端点列表(一项.get('readable'))
            可写=分享类型工具.读端点列表(一项.get('writable'))
            if 可读 is None or 可写 is None:
                continue
            能力组.append({'plugin':插件,'readable':可读,'writable':可写})
        return 能力组
