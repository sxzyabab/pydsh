'令牌认证：为浏览器与 API 各发一枚签名 cookie，签名密钥存在 credentials 里'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import hashlib
import hmac
import json
import secrets
import threading
import time
import base64
from email.utils import formatdate as 格式化日期
from urllib.parse import urlparse as 解析网址
from dataclasses import dataclass as 数据类
from ...依赖.cordis import 服务
from ...凭据.凭据 import 凭证键,授权记录
from .异常 import 认证错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
__all__=['包名','令牌认证插件','令牌认证','认证错误','连接路径']

包名='@deepseek-ai/dsh-host-authentication-token'
连接路径='/connect'#API 操作者换取凭据的路径

认证记录键=凭证键('client-connection','browser-session')#浏览器会话密钥的记录键
一天毫秒=24*60*60*1000#cookie 时长换算
密钥字节=32#签名密钥长度
令牌查询名='token'#启动令牌的查询参数名
cookie前缀='dsh-auth-'#按来源区分的 cookie 名
浏览器载荷版本=1#浏览器 cookie 版本
请求载荷版本=2#API cookie 版本
存储密钥版本=1#记录里的密钥版本


@数据类(frozen=True)
class 会话载荷:
    '校验通过的 cookie 载荷。接口版才有操作者标识'
    版本:int
    来源:str
    签发毫秒:int
    到期毫秒:int
    操作者标识:str|None=None


def _编码base64url(数据:bytes)->str:
    '按 base64url 编码并去掉填充'
    return base64.urlsafe_b64encode(数据).decode('ascii').rstrip('=')


def _解码base64url(文本:str)->bytes|None:
    '按 base64url 解码，失败返回 None'
    try:
        补足='='*((4-len(文本)%4)%4)
        return base64.urlsafe_b64decode(文本+补足)
    except (ValueError,TypeError):
        return None


def _求签名(密钥:bytes,正文:str)->bytes:
    '对正文求 HMAC-SHA256'
    return hmac.new(密钥,正文.encode('utf-8'),hashlib.sha256).digest()


def _cookie名(来源:str)->str:
    '按来源算 cookie 名，避免不同来源互相覆盖'
    return cookie前缀+_编码base64url(hashlib.sha256(来源.encode('utf-8')).digest())


def _请求来源(头表:dict,是否安全:bool)->str|None:
    '按 Host 头算来源。安全连接取 origin，明文取 host'
    主机=头表.get('host')
    if 主机 is None:
        return None
    try:
        解析=解析网址(('https:' if 是否安全 else 'http:')+'//'+主机)
    except ValueError:
        return None
    return 解析.origin if 是否安全 else 解析.netloc


def _取cookie(头值:str,名:str)->str|None:
    '只认自己写下的那一个 cookie，不做通用 cookie 解析'
    for 段 in 头值.split(';'):
        等号=段.find('=')
        if 等号<0 or 段[:等号].strip()!=名:
            continue
        return 段[等号+1:].strip()
    return None


def _序列化cookie(名:str,值:str,到期毫秒:int,最大秒数:int,是否安全:bool)->str:
    '固定属性的会话 cookie。名字与值都是 cookie 安全的 base64url'
    属性=f'{名}={值}; Max-Age={最大秒数}; Path=/; Expires={_http日期(到期毫秒)}; HttpOnly; SameSite=Strict'
    return 属性+'; Secure' if 是否安全 else 属性


def _http日期(纪元毫秒:int)->str:
    '纪元毫秒转 HTTP 日期串'
    return 格式化日期(纪元毫秒/1000,usegmt=True)


def _编码cookie(载荷:会话载荷,密钥:bytes)->str:
    '把载荷与签名拼成 v<版本>.<正文>.<签名>'
    原始={'version':载荷.版本,'authority':载荷.来源,'issuedAt':载荷.签发毫秒,'expiresAt':载荷.到期毫秒}
    if 载荷.操作者标识 is not None:
        原始['id']=载荷.操作者标识
    正文=_编码base64url(json.dumps(原始,ensure_ascii=False,separators=(',',':')).encode('utf-8'))
    签名=_编码base64url(_求签名(密钥,正文))
    return f'v{载荷.版本}.{正文}.{签名}'


def _解码cookie(值:str,密钥:bytes)->会话载荷|None:
    '校验签名与字段后还原载荷，任一处不对返回 None'
    #必须是 v<版本>.<正文>.<签名> 三段，且版本只认 v1、v2
    片段=值.split('.')
    if len(片段)!=3:
        return None
    版本,正文,签名文本=片段
    if 版本 not in ('v1','v2') or 正文=='' or 签名文本=='':
        return None
    实际签名=_解码base64url(签名文本)
    if 实际签名 is None:
        return None
    #签名等长后再比，避免按内容提前返回
    期望签名=_求签名(密钥,正文)
    if len(实际签名)!=len(期望签名) or not hmac.compare_digest(实际签名,期望签名):
        return None
    #正文必须是带 version 的对象，时刻字段必须是整数
    正文字节=_解码base64url(正文)
    if 正文字节 is None:
        return None
    try:
        解码=json.loads(正文字节.decode('utf-8'))
    except (ValueError,UnicodeDecodeError):
        return None
    if not isinstance(解码,dict):
        return None
    if 'version' not in 解码 or 解码['version'] not in (浏览器载荷版本,请求载荷版本):
        return None
    if 版本!=f"v{解码['version']}":
        return None
    if 'authority' not in 解码 or not isinstance(解码['authority'],str):
        return None
    for 键 in ('issuedAt','expiresAt'):
        if 键 not in 解码 or isinstance(解码[键],bool) or not isinstance(解码[键],int):
            return None
    #浏览器版没有 id；API 版的 id 必须是非空字符串
    操作者标识=None
    if 解码['version']==请求载荷版本:
        if 'id' not in 解码 or not isinstance(解码['id'],str) or 解码['id']=='':
            return None
        操作者标识=解码['id']
    return 会话载荷(解码['version'],解码['authority'],解码['issuedAt'],解码['expiresAt'],操作者标识)


class 令牌认证(服务):
    '进程启动令牌换取持久签名 cookie。密钥在激活时读入并一直留在内存里'
    依赖=['credentials']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '读签名密钥，算好 cookie 寿命'
        super().__init__(上下文,'connectionAuthentication')
        最大天数=(配置值['cookieMaxAgeDays'] if 配置值 is not None and 'cookieMaxAgeDays' in 配置值 else 30)
        if isinstance(最大天数,bool) or not isinstance(最大天数,int) or 最大天数<1:
            raise 认证错误('cookieMaxAgeDays 必须是正整数')
        自身._最大毫秒=最大天数*一天毫秒
        自身._启动令牌=_编码base64url(secrets.token_bytes(密钥字节))
        自身._密钥=自身._初始化密钥()
        自身._api操作者={}#操作者 id → 操作者对象
        自身._锁=threading.RLock()

    def _初始化密钥(自身)->bytes:
        '取持久签名密钥，没有就生成一份写进凭据'
        提供方=自身.所属上下文.credentials
        现存=提供方.读取记录(认证记录键)
        if 现存 is not None:
            密钥=自身._从记录取密钥(现存)
            if 密钥 is not None:
                return 密钥
        def 写入(当前:object)->object:
            '已有记录就不动'
            if 当前 is not None:
                return None
            return 授权记录('grant',{'version':存储密钥版本,'secret':_编码base64url(secrets.token_bytes(密钥字节))})
        记录=提供方.修改记录(认证记录键,写入)
        密钥=自身._从记录取密钥(记录)
        if 密钥 is None:
            raise 认证错误('浏览器会话凭据记录没有建立成功')
        return 密钥
    def _从记录取密钥(自身,记录:object)->bytes|None:
        '按记录格式取密钥字节，格式不对抛错'
        if 记录 is None:
            return None
        if 记录.种类!='grant' or not isinstance(记录.载荷,dict):
            raise 认证错误('浏览器会话凭据记录的格式不受支持')
        载荷=记录.载荷
        if 载荷.get('version')!=存储密钥版本:
            raise 认证错误('浏览器会话凭据记录的格式不受支持')
        原值=载荷.get('secret')
        if not isinstance(原值,str):
            raise 认证错误('浏览器会话凭据记录的密钥非法')
        密钥=_解码base64url(原值)
        if 密钥 is None or len(密钥)!=密钥字节:
            raise 认证错误('浏览器会话凭据记录的密钥非法')
        return 密钥

    def 认证网址(自身,基网址:str)->str:
        '在本进程的入口网址上带上启动令牌'
        解析=解析网址(基网址)
        查询=解析.query
        令牌参数=f'{令牌查询名}={自身._启动令牌}'
        新查询=令牌参数 if 查询=='' else 查询+'&'+令牌参数
        return 解析._replace(query=新查询).geturl()

    def 是否已认证(自身,头表:dict,是否安全:bool=False)->bool:
        '校验来源绑定的浏览器 cookie'
        载荷=自身._认证(头表,是否安全)
        return 载荷 is not None and 载荷.版本==浏览器载荷版本

    def 认证接口(自身,头表:dict,是否安全:bool=False)->str|None:
        '校验 API cookie，不创建也不复活操作者'
        载荷=自身._认证(头表,是否安全)
        if 载荷 is None or 载荷.版本!=请求载荷版本:
            return None
        return 载荷.操作者标识

    def _认证(自身,头表:dict,是否安全:bool)->会话载荷|None:
        '共用校验：来源、cookie 名、签名、有效期'
        来源=_请求来源(头表,是否安全)
        原cookie=头表.get('cookie')
        if 来源 is None or 原cookie is None:
            return None
        值=_取cookie(原cookie,_cookie名(来源))
        if 值 is None:
            return None
        载荷=_解码cookie(值,自身._密钥)
        if 载荷 is None or 载荷.来源!=来源:
            return None
        现在=int(time.time()*1000)
        if 载荷.签发毫秒>现在 or 载荷.到期毫秒<=现在:
            return None
        if 载荷.到期毫秒<=载荷.签发毫秒:
            return None
        if 载荷.到期毫秒-载荷.签发毫秒>自身._最大毫秒:
            return None
        return 载荷

    def 建立操作者(自身,操作者标识:str)->str:
        '记下一个 API 操作者，供 cookie 里的 id 找回'
        with 自身._锁:
            自身._api操作者[操作者标识]=操作者标识
        return 操作者标识

    def 撤销操作者(自身,操作者标识:str):
        '撤下一个 API 操作者'
        with 自身._锁:
            自身._api操作者.pop(操作者标识,None)


class 令牌认证插件:
    '挂上认证服务'
    依赖=['credentials']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        服务实例=令牌认证(上下文,配置值)
        上下文.提供服务('connectionAuthentication',服务实例)
        def 挂入口()->可调用:
            '把带令牌的入口网址交给网页服务器'
            def 补入口(基网址:str,条目表:list):
                '追加一条打开本页的入口'
                条目表.append({'label':'dsh web','url':服务实例.认证网址(基网址),'open':True})
            return 上下文.监听('webserver/entry-url',补入口)
        上下文.副作用(挂入口,'host-authentication-token: entry url')

default=令牌认证插件