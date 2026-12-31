'持久的远程浏览器会话凭据，与 Token 登录和运行时对端无关'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import hashlib
lazy import hmac
lazy import json
lazy import secrets
lazy import time
lazy from urllib.parse import urlsplit
lazy from ....凭据.凭据 import 凭证工具,授权记录
lazy from .编解码 import 编码base64url,解码base64url
lazy from ..异常 import 远程认证错误,远程凭据损坏,远程凭据不可用,远程认证寿命非法
if 仅类型检查:
    from ....凭据.凭据 import 凭证提供方

__all__=['远程浏览器认证']

记录键=凭证工具.凭证键('client-remote-connection','browser-session')
版本=1
密钥字节数=32
日毫秒=86400000
最大日期毫秒=8640000000000000
摘要=hashlib.sha256
签名=hmac.new
安全相等=hmac.compare_digest

def 是记录(值:object)->bool:
    '普通对象且非数组'
    return isinstance(值,dict)

def 读密钥(值:object)->bytes|None:
    '从凭据记录取出 32 字节签名密钥。格式不对抛损坏'
    if 值 is None:
        return None
    if 值.种类!='grant' or not 是记录(值.载荷):
        raise 远程凭据损坏('远程浏览器会话凭据格式不受支持；启用远程登录前请恢复凭据记录。')
    载荷=值.载荷
    if 载荷.get('version')!=版本 or len(载荷)!=2 or not isinstance(载荷.get('secret'),str):
        raise 远程凭据损坏('远程浏览器会话凭据格式不受支持；启用远程登录前请恢复凭据记录。')
    密钥=解码base64url(载荷['secret'])
    if 密钥 is None or len(密钥)!=密钥字节数:
        raise 远程凭据损坏('远程浏览器会话凭据含无效签名密钥；启用远程登录前请恢复凭据记录。')
    return 密钥

def 初始化密钥(凭据:凭证提供方)->bytes:
    '已有则原样读出；没有则原子写入一份'
    载荷={'version':版本,'secret':编码base64url(secrets.token_bytes(密钥字节数))}
    try:
        def 变更(当前:object)->授权记录|None:
            '已有则校验后不动；没有则写入'
            if 当前 is not None:
                读密钥(当前)
                return None
            return 授权记录('grant',载荷)
        存下=凭据.修改记录(记录键,变更)
    except 远程认证错误:
        raise
    except Exception as 错误:
        raise 远程凭据不可用('远程浏览器会话凭据无法加载；启用远程登录前请检查凭据提供方。') from 错误
    密钥=读密钥(存下)
    if 密钥 is None:
        raise 远程凭据不可用('远程浏览器会话凭据未保存；启用远程登录前请配置可写凭据提供方。')
    return 密钥

def 取头(头表:object,名:str)->str|None:
    '小写名取字符串头'
    if hasattr(头表,'get') and not isinstance(头表,dict):
        值=头表.get(名)
        return 值 if isinstance(值,str) else None
    值=头表.get(名) if isinstance(头表,dict) else None
    return 值 if isinstance(值,str) else None

def 受众(请求:object,安全:bool)->str|None:
    '由 Host 头拼出协议源。非法 Host 返回 None'
    头表=请求['headers'] if isinstance(请求,dict) else getattr(请求,'headers',{})
    主机=取头(头表,'host')
    if 主机 is None or 主机=='' or any(字符 in 主机 for 字符 in ' \t\r\n/\\?#@'):
        return None
    try:
        return urlsplit(('https:' if 安全 else 'http:')+'//'+主机).geturl().rstrip('/')
    except Exception:
        return None

def Cookie名(权威:str)->str:
    '按权威散列命名，隔离不同监听器'
    return 'dsh-remote-'+编码base64url(摘要(权威.encode('utf-8')).digest())

def Cookie值(原文:str,名:str)->str|None:
    '同名只允许出现一次'
    找到=None
    for 段 in 原文.split(';'):
        位置=段.find('=')
        if 位置==-1 or 段[:位置].strip()!=名:
            continue
        if 找到 is not None:
            return None
        找到=段[位置+1:].strip()
    return 找到

def 解析载荷(正文:bytes)->dict|None:
    '四个字段齐全且整数合法才收'
    try:
        值=json.loads(正文.decode('utf-8'))
    except Exception:
        return None
    if not 是记录(值) or len(值)!=4 or 值.get('version')!=版本:
        return None
    if not isinstance(值.get('authority'),str):
        return None
    签发=值.get('issuedAt')
    过期=值.get('expiresAt')
    if not isinstance(签发,int) or 签发<0 or not isinstance(过期,int) or 过期>最大日期毫秒:
        return None
    return {'version':版本,'authority':值['authority'],'issuedAt':签发,'expiresAt':过期}

class 远程浏览器认证:
    '固定寿命的签名密钥与 Cookie 签发/校验'
    def __init__(自身,密钥:bytes,寿命毫秒:int):
        '由 创建 调用'
        自身.密钥=密钥
        自身.寿命毫秒=寿命毫秒

    @staticmethod
    def 创建(凭据:凭证提供方,Cookie最大天数:int)->远程浏览器认证:
        '加载或原子创建签名密钥。寿命须为正整数天且不溢出时间戳'
        寿命毫秒=Cookie最大天数*日毫秒
        if not isinstance(Cookie最大天数,int) or Cookie最大天数<=0:
            raise 远程认证寿命非法('cookieMaxAgeDays 必须是受支持时间戳范围内的正整数天。')
        if 寿命毫秒<=0 or int(time.time()*1000)+寿命毫秒>最大日期毫秒:
            raise 远程认证寿命非法('cookieMaxAgeDays 必须是受支持时间戳范围内的正整数天。')
        return 远程浏览器认证(初始化密钥(凭据),寿命毫秒)

    def 创建会话Cookie(自身,请求:object,安全:bool)->str|None:
        '签发 Set-Cookie。认不出受众则返回 None。本方法不认证调用方'
        权威=受众(请求,安全)
        if 权威 is None:
            return None
        签发于=int(time.time()*1000)
        过期于=签发于+自身.寿命毫秒
        载荷={'version':版本,'authority':权威,'issuedAt':签发于,'expiresAt':过期于}
        正文=编码base64url(json.dumps(载荷,separators=(',',':')).encode('utf-8'))
        签名前=f'v{版本}.{正文}'
        签=编码base64url(签名(自身.密钥,签名前.encode('utf-8'),digestmod=摘要).digest())
        from email.utils import formatdate
        Cookie=f'{Cookie名(权威)}={签名前}.{签}; Max-Age={自身.寿命毫秒//1000}; Path=/; Expires={formatdate(过期于/1000,usegmt=True)}; HttpOnly; SameSite=Strict'
        return Cookie+'; Secure' if 安全 else Cookie

    def 已认证(自身,请求:object,安全:bool)->bool:
        '一条无歧义、未过期、权威匹配的 Cookie 才为真'
        权威=受众(请求,安全)
        头表=请求['headers'] if isinstance(请求,dict) else getattr(请求,'headers',{})
        Cookie串=取头(头表,'cookie')
        if 权威 is None or Cookie串 is None:
            return False
        值=Cookie值(Cookie串,Cookie名(权威))
        if 值 is None:
            return False
        段=值.split('.')
        if len(段)!=3 or 段[0]!=f'v{版本}':
            return False
        版本号,正文,签文=段
        给出=解码base64url(签文)
        期望=签名(自身.密钥,f'{版本号}.{正文}'.encode('utf-8'),digestmod=摘要).digest()
        if 给出 is None or len(给出)!=len(期望) or not 安全相等(给出,期望):
            return False
        字节=解码base64url(正文)
        if 字节 is None:
            return False
        载荷=解析载荷(字节)
        if 载荷 is None or 载荷['authority']!=权威:
            return False
        现在=int(time.time()*1000)
        return (
            载荷['issuedAt']<=现在
            and 载荷['expiresAt']>现在
            and 载荷['expiresAt']>载荷['issuedAt']
            and 载荷['expiresAt']-载荷['issuedAt']<=自身.寿命毫秒
        )
