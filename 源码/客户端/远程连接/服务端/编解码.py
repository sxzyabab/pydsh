'URL 安全的 base64，供会话 Cookie 与登录令牌使用'
from __future__ import annotations
lazy import base64 as _base64
lazy import re as _re

__all__=['编码base64url','解码base64url']

编码=_base64.b64encode
解码=_base64.b64decode
无填充=_re.compile(r'^[A-Za-z0-9_-]+$')

def 编码base64url(字节:bytes)->str:
    '无填充、URL 安全'
    文本=编码(字节).decode('ascii')
    return 文本.replace('+','-').replace('/','_').rstrip('=')

def 解码base64url(值:object)->bytes|None:
    '只接受规范、非空的 URL 安全文本。非法返回 None'
    if not isinstance(值,str) or 无填充.fullmatch(值) is None or len(值)%4==1:
        return None
    填充='='*((4-len(值)%4)%4)
    字节=解码(值.replace('-','+').replace('_','/')+填充)
    return 字节 if 编码base64url(字节)==值 else None
