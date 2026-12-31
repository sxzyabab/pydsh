'本地 HTTP(S) 抓取提供方的 URL 校验与内容类型分类——纯的、不碰网络的一半'
from __future__ import annotations
lazy import re
lazy from urllib.parse import urlparse as 解析网址
lazy from ..web import 网址非法,网址被拒绝

可抓取种类=('html','text')
媒体类型去参=re.compile(r';.*\Z',re.S)#行尾用 \Z，re.S 时 $ 会停在换行

def 校验抓取网址(输入:str,最大网址长度:int)->object:
    """发出请求前只留 http(s)，拒绝超长和内嵌凭证。
    urlparse 不抛，缺 scheme 或 netloc 才算畸形"""
    if len(输入)>最大网址长度:
        raise 网址非法(f'URL 超过了 {最大网址长度} 的长度上限')
    网址=解析网址(输入)
    if 网址.scheme not in ('http','https') or 网址.netloc=='':
        协议=网址.scheme+':' if 网址.scheme else ''#对齐 URL.protocol，带冒号
        if 网址.scheme not in ('http','https'):
            raise 网址非法(f'不支持的 URL 协议 {协议!r}（只允许 http 与 https）')
        raise 网址非法(f'URL 非法: {输入}')
    if (网址.username is not None and len(网址.username)>0) or (网址.password is not None and len(网址.password)>0):#空串不算凭证
        raise 网址被拒绝('URL 里不允许带凭证')
    return 网址

def 分类内容类型(内容类型:str|None)->str|None:
    'html 与 xhtml 分成 html，其余 text 和结构化文本分成 text'
    原文='' if 内容类型 is None else 内容类型
    媒体类型=媒体类型去参.sub('',原文,count=1).strip().lower()#只剥第一处分号后的参数
    if 媒体类型=='text/html' or 媒体类型=='application/xhtml+xml':
        return 'html'
    if 媒体类型.startswith('text/'):
        return 'text'
    if 媒体类型=='application/json' or 媒体类型=='application/xml' or 媒体类型.endswith('+json') or 媒体类型.endswith('+xml'):
        return 'text'
    return None
