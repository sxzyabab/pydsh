'服务持有的一次性浏览器登录邀请'
from __future__ import annotations
lazy import hashlib
lazy import hmac
lazy import secrets
lazy import time
lazy import uuid
lazy from urllib.parse import urlsplit,urlunsplit,urlencode,parse_qsl
lazy from ..异常 import 远程连接错误
lazy from .编解码 import 编码base64url

__all__=['登录票据仓']

摘要=hashlib.sha256
安全相等=hmac.compare_digest

class 登录票据仓:
    '同一时刻只保留一张待用邀请；再生替换旧票'
    def __init__(自身):
        '空仓'
        自身.票=None

    def 创建(自身,根地址:str,寿命毫秒:int)->dict:
        '换成新随机凭据。返回唯一带明文的响应'
        令牌=编码base64url(secrets.token_bytes(32))
        标识=str(uuid.uuid4())
        过期于=int(time.time()*1000)+寿命毫秒
        拆=urlsplit(根地址)
        路径=拆.path if 拆.path.endswith('/') else 拆.path+'/'
        查询=urlencode([('login','qr')])
        链接=urlunsplit((拆.scheme,拆.netloc,路径,查询,令牌))
        if len(链接.encode('utf-8'))>2331:
            raise 远程连接错误('应用网址超过二维码容量 (remote-connection/url-too-long)。')
        自身.票={'kind':'pending','id':标识,'expiresAt':过期于,'digest':摘要(令牌.encode('utf-8')).digest()}
        return {'id':标识,'url':链接,'lifetimeMs':寿命毫秒}

    def 状态(自身,标识:str|None)->str:
        '不泄露凭据。无标识为 none；被替换为 replaced'
        if 标识 is None:
            return 'none'
        自身._过期()
        票=自身.票
        if 票 is None or 票['id']!=标识:
            return 'replaced'
        return 票['kind']

    def 取消(自身,标识:str):
        '只取消点名的待用票；过期票不能取消替换票'
        自身._过期()
        票=自身.票
        if 票 is not None and 票['id']==标识 and 票['kind']=='pending':
            自身.票={'kind':'cancelled','id':标识,'expiresAt':票['expiresAt']}

    def 消费(自身,令牌:str)->bool:
        '原子校验并消费。成功一次后不可再用'
        自身._过期()
        票=自身.票
        if 票 is None or 票['kind']!='pending':
            return False
        if not 安全相等(票['digest'],摘要(令牌.encode('utf-8')).digest()):
            return False
        自身.票={'kind':'used','id':票['id'],'expiresAt':票['expiresAt']}
        return True

    def 拆除(自身):
        '插件卸载时丢掉明文摘要'
        自身.票=None

    def _过期(自身):
        '待用且到点则标 expired'
        票=自身.票
        if 票 is not None and 票['kind']=='pending' and int(time.time()*1000)>=票['expiresAt']:
            自身.票={'kind':'expired','id':票['id'],'expiresAt':票['expiresAt']}
