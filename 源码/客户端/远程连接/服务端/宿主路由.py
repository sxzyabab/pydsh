'匿名一次性凭据兑换。应用 RPC 仍走已认证路径'
from __future__ import annotations
lazy import json,re
lazy from urllib.parse import urlsplit,parse_qs
lazy from ....宿主.web服务器 import 桥接响应

__all__=['是二维码登录','处理登录']

响应头={
    'cache-control':'no-store',
    'referrer-policy':'no-referrer',
    'x-content-type-options':'nosniff',
    'content-security-policy':"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
}

def 是二维码登录(网址:object)->bool:
    '恰好一个 login=qr，且没有 token 查询'
    拆=urlsplit(网址) if isinstance(网址,str) else 网址
    查询=parse_qs(拆.query,keep_blank_values=True)
    模式=查询.get('login') or []
    return len(模式)==1 and 模式[0]=='qr' and 'token' not in 查询

def 处理登录(路由:dict,请求:object)->桥接响应:
    '兑换原始 base64url 凭据，返回应答。成功才发远程浏览器 Cookie'
    if 路由.get('已停'):
        return 桥接响应(None,503,响应头)
    根=urlsplit(路由['root'])
    主机头=请求.headers.get('host') if hasattr(请求,'headers') else None
    if 主机头 is None or urlsplit(根.scheme+'//'+主机头).netloc!=根.netloc:
        return 桥接响应(None,403,响应头)
    if not 路由['available']:
        return 桥接响应(None,403,响应头)
    类型=请求.headers.get('content-type') if hasattr(请求,'headers') else None
    if 类型 is None or 类型.split(';',1)[0].strip().lower()!='text/plain':
        return 桥接响应(None,400,响应头)
    声明长度=请求.headers.get('content-length') if hasattr(请求,'headers') else None
    if 声明长度 is not None and int(声明长度)>43:
        return 桥接响应(None,413,{**响应头,'connection':'close'})
    正文=b''
    if hasattr(请求,'_瓶'):
        正文=请求._瓶.get_data(cache=False) or b''
    elif hasattr(请求,'get_data'):
        正文=请求.get_data(cache=False) or b''
    if len(正文)>43:
        return 桥接响应(None,413,{**响应头,'connection':'close'})
    if 路由.get('已停'):
        return 桥接响应(None,503,响应头)
    令牌=正文.decode('utf-8')
    if re.fullmatch(r'[A-Za-z0-9_-]{43}',令牌) is None:
        return 桥接响应(None,400,响应头)
    if not 路由['consume'](令牌):
        return 桥接响应(
            json.dumps({'code':'invalid-or-expired'}),
            410,
            {**响应头,'content-type':'application/json; charset=utf-8'},
        )
    Cookie=路由['issueCookie'](请求)
    if Cookie is None:
        return 桥接响应(None,403,响应头)
    if 根.scheme=='https' and '; Secure' not in Cookie:
        Cookie=Cookie+'; Secure'
    return 桥接响应(None,204,{**响应头,'set-cookie':Cookie})
