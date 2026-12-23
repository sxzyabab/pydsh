'轻量持久化观察用的不透明修订身份'
from __future__ import annotations

会话持久化修订品牌='SessionPersistenceRevision'#Branded<'SessionPersistenceRevision'> 类型层名

def 会话持久化修订(修订令牌:object)->object:
    '给后端修订打品牌，运行时原样返回'
    return 修订令牌
