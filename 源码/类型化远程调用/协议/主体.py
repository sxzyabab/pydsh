'读取当前远程调用的非所有者调用者'
from __future__ import annotations
__all__=['调用主体工具']

class 调用主体工具:
    '从网关调用对象上读出调用方身份'
    @staticmethod
    def 主体于(调用:object)->dict|None:
        '调用外和所有者都返回空。调用是网关调用对象，对等端与主体是线协议字典'
        if 调用 is None:
            return None
        对等=调用.peer
        if 对等 is None or 'principal' not in 对等:
            return None
        主体=对等['principal']
        if 主体 is None or 主体.get('kind')=='owner':
            return None
        return 主体

