'令牌认证：为浏览器与 API 各发一枚签名 cookie，签名密钥存在 credentials 里'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import hashlib
lazy import hmac
lazy import json
lazy import secrets
lazy import threading
lazy import time
lazy import base64
lazy from email.utils import formatdate as 格式化日期
lazy from urllib.parse import urlparse as 解析网址
lazy from dataclasses import dataclass as 数据类
lazy from ...依赖.cordis import 服务
lazy from ...凭据.凭据 import 凭证工具,授权记录
lazy from .异常 import 认证错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
__all__=['包名','令牌认证插件','令牌认证','认证错误','连接路径']

包名='@deepseek-ai/dsh-host-authentication-token'
连接路径='/connect'#API 操作者换取凭据的路径

认证记录键=凭证工具.凭证键('client-connection','browser-session')#浏览器会话密钥的记录键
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


class 令牌认证工具:
    '会话 cookie 的编码、签名与校验'
    @staticmethod
    def 编码base64url(数据:bytes)->str:
        '按 base64url 编码并去掉填充'
        return base64.urlsafe_b64encode(数据).decode('ascii').rstrip('=')

    @staticmethod
    def 解码base64url(文本:str)->bytes|None:
        '按 base64url 解码，失败返回 None'
        try:
            补足='='*((4-len(文本)%4)%4)
            return base64.urlsafe_b64decode(文本+补足)
        except (ValueError,TypeError):
            return None

    @staticmethod
    def 求签名(密钥:bytes,正文:str)->bytes:
        '对正文求 HMAC-SHA256'
        return hmac.new(密钥,正文.encode('utf-8'),hashlib.sha256).digest()

def _序列化cookie(名:str,值:str,到期毫秒:int,最大秒数:int,是否安全:bool)->str:
    '固定属性的会话 cookie。名字与值都是 cookie 安全的 base64url'
    属性=f'{名}={值}; Max-Age={最大秒数}; Path=/; Expires={格式化日期(到期毫秒/1000,usegmt=True)}; HttpOnly; SameSite=Strict'
    return 属性+'; Secure' if 是否安全 else 属性

def _编码cookie(载荷:会话载荷,密钥:bytes)->str:
    '把载荷与签名拼成 v<版本>.<正文>.<签名>'
    原始={'version':载荷.版本,'authority':载荷.来源,'issuedAt':载荷.签发毫秒,'expiresAt':载荷.到期毫秒}
    if 载荷.操作者标识 is not None:
        原始['id']=载荷.操作者标识
    正文=令牌认证工具.编码base64url(json.dumps(原始,ensure_ascii=False,separators=(',',':')).encode('utf-8'))
    签名=令牌认证工具.编码base64url(令牌认证工具.求签名(密钥,正文))
    return f'v{载荷.版本}.{正文}.{签名}'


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
        自身._启动令牌=令牌认证工具.编码base64url(secrets.token_bytes(密钥字节))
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
            return 授权记录('grant',{'version':存储密钥版本,'secret':令牌认证工具.编码base64url(secrets.token_bytes(密钥字节))})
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
        密钥=令牌认证工具.解码base64url(原值)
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
        主机=头表.get('host')
        if 主机 is None:
            来源=None
        else:
            try:
                解析=解析网址(('https:' if 是否安全 else 'http:')+'//'+主机)
            except ValueError:
                来源=None
            else:
                来源=解析.origin if 是否安全 else 解析.netloc
        原cookie=头表.get('cookie')
        if 来源 is None or 原cookie is None:
            return None
        名=cookie前缀+令牌认证工具.编码base64url(hashlib.sha256(来源.encode('utf-8')).digest())
        值=None
        for 段 in 原cookie.split(';'):
            等号=段.find('=')
            if 等号<0 or 段[:等号].strip()!=名:
                continue
            值=段[等号+1:].strip()
            break
        if 值 is None:
            return None
        片段=值.split('.')
        if len(片段)!=3:
            return None
        版本,正文,签名文本=片段
        if 版本 not in ('v1','v2') or 正文=='' or 签名文本=='':
            return None
        实际签名=令牌认证工具.解码base64url(签名文本)
        if 实际签名 is None:
            return None
        期望签名=令牌认证工具.求签名(自身._密钥,正文)
        if len(实际签名)!=len(期望签名) or not hmac.compare_digest(实际签名,期望签名):
            return None
        正文字节=令牌认证工具.解码base64url(正文)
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
        操作者标识=None
        if 解码['version']==请求载荷版本:
            if 'id' not in 解码 or not isinstance(解码['id'],str) or 解码['id']=='':
                return None
            操作者标识=解码['id']
        载荷=会话载荷(解码['version'],解码['authority'],解码['issuedAt'],解码['expiresAt'],操作者标识)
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