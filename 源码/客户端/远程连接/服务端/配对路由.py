'匿名配对路由。正文超过 1KiB 回 413 并切断连接'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import json
lazy import re
lazy from urllib.parse import urlsplit
lazy from ....宿主.web服务器 import 桥接响应,绑定地址工具
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from .配对申请 import 配对申请仓

__all__=['登记配对路由','处理配对','发送']

最大正文=1024
票输入=re.compile(r'^[A-Za-z0-9_-]{43}$')
uuid形态=re.compile(
    r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$'
)

def 登记配对路由(上下文:上下文,申请仓:配对申请仓,已停判定:可调用,签发Cookie:可调用)->可调用:
    '登记 request/status/cancel。返回拆除器'
    拆除们=[]
    for 操作 in ('request','status','cancel'):
        def 处理(请求:object,操作名:str=操作)->桥接响应:
            '同步处理一条配对 POST，返回应答'
            return 处理配对(上下文,申请仓,已停判定,签发Cookie,操作名,请求)
        拆除们.append(上下文.webServer.登记路由({
            'kind':'exact',
            'path':f'/pairing/{操作}',
            'fetch':处理,
            'methods':['POST'],
        }))
    def 拆除():
        '先清空票再拆路由'
        申请仓.清空()
        for 项 in 拆除们:
            项()
    return 拆除

def 处理配对(上下文:上下文,申请仓:配对申请仓,已停判定:可调用,签发Cookie:可调用,操作:str,请求:object)->桥接响应:
    '一条匿名配对交换，返回应答'
    if 已停判定():
        return 发送(503,{'status':'unavailable'})
    if 请求.method!='POST':
        return 发送(405,{'status':'invalid'},{'allow':'POST'})
    主机=请求.headers.get('host')
    if 主机 is None:
        return 发送(400,{'status':'invalid'})
    权威=urlsplit(上下文.webServer.协议+'//'+主机).geturl().rstrip('/')
    类型=请求.headers.get('content-type') or ''
    if 类型.split(';',1)[0].strip().lower()!='application/json':
        return 发送(400,{'status':'invalid'})
    正文=b''
    if hasattr(请求,'_瓶'):
        正文=请求._瓶.get_data(cache=False) or b''
    if len(正文)>最大正文:
        return 发送(413,{'status':'invalid'},{'connection':'close'})
    try:
        值=json.loads(正文.decode('utf-8'))
    except Exception:
        return 发送(400,{'status':'invalid'})
    if not isinstance(值,dict) or set(值.keys())!={'id','secret'}:
        return 发送(400,{'status':'invalid'})
    标识=值.get('id')
    密钥=值.get('secret')
    if not isinstance(标识,str) or uuid形态.fullmatch(标识) is None:
        return 发送(400,{'status':'invalid'})
    if not isinstance(密钥,str) or 票输入.fullmatch(密钥) is None:
        return 发送(400,{'status':'invalid'})
    if 已停判定():
        return 发送(503,{'status':'unavailable'})
    if 操作=='request':
        地址=None
        if hasattr(请求,'_瓶') and 请求._瓶.environ.get('REMOTE_ADDR'):
            try:
                地址=绑定地址工具.规范化绑定地址(请求._瓶.environ['REMOTE_ADDR'])
            except Exception:
                地址=None
        票=申请仓.创建(权威,地址,{'id':标识,'secret':密钥})
        if 票 is None:
            return 发送(429,{'status':'busy'})
        return 发送(200,票)
    def 签()->str|None:
        '批准后签发 Cookie，https 公告根补 Secure'
        Cookie=签发Cookie(请求)
        if Cookie is None:
            return None
        if urlsplit(上下文.webApp.getAdvertisedUrl()).scheme=='https' and '; Secure' not in Cookie:
            return Cookie+'; Secure'
        return Cookie
    结果=申请仓.轮询(标识,密钥,权威,操作=='cancel',签)
    if 结果.get('status')=='completed':
        return 发送(200,{'status':'completed'},{'set-cookie':结果['cookie']})
    状态码=429 if 结果.get('status')=='slow-down' else (503 if 结果.get('status')=='unavailable' else 200)
    return 发送(状态码,结果)

def 发送(状态:int,正文:dict,额外头:dict|None=None)->桥接响应:
    'JSON 应答'
    头={'content-type':'application/json; charset=utf-8','cache-control':'no-store'}
    if 额外头:
        头.update(额外头)
    return 桥接响应(json.dumps(正文,ensure_ascii=False),状态,头)
