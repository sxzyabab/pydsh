'一位分享读者在所有者宿主上的调用身份。会话日志里只留分享和中继断言的身份'
from __future__ import annotations
__all__=['构造分享查看者主体','获取分享查看者']

def 构造分享查看者主体(分享标识:str,行动者:dict)->dict:
    '凭据和头像不进持久化的主体。显示名只用于归属'
    身份={'providerId':行动者['providerId'],'tenantId':行动者['tenantId'],'subjectId':行动者['subjectId']}
    if 'displayName' in 行动者 and 行动者['displayName'] is not None:
        身份['displayName']=行动者['displayName']
    return {'kind':'share-viewer','shareId':分享标识,'actor':身份}

def 获取分享查看者(主体:object)->dict|None:
    '不是 share-viewer 就没有'
    if isinstance(主体,dict) and 主体.get('kind')=='share-viewer':
        return 主体
    return None
