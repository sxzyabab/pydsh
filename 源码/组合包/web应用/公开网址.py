'本组合包 publicUrl 配置与命令行启动共用的公开 HTTP(S) 根解析'
from __future__ import annotations
lazy import ipaddress,re,urllib.parse
lazy from dataclasses import dataclass as 数据类
lazy from .异常 import 网页错误

__all__=['网址']

六版地址=ipaddress.IPv6Address
解析网址=urllib.parse.urlparse


@数据类(frozen=True)
class 网址:
    '解析后的公告根，根网址以斜杠结尾'
    根网址:str

    @classmethod
    def 解析(类,值:str,标签:str='publicUrl')->网址:
        '解析公告用的公开 HTTP(S) 根。拒绝 WHATWG 会单独收下的危险写法，路径收成以 / 结尾'
        #空白和控制字符先于协议检查
        if re.search(r'[\x00-\x20\x7f]',值) is not None:
            raise 网页错误(标签+' 不能包含 ASCII 空白或控制字符')
        if re.match(r'^https?://',值,re.IGNORECASE) is None:
            raise 网页错误(标签+' 必须是形如 http(s)://主机[/前缀] 的绝对 http 或 https 网址')
        if ('?' in 值) or ('#' in 值):
            raise 网页错误(标签+' 不能包含查询或片段（? 或 #）')
        #用户信息在第一个路径斜杠前的原始权威里；空权威（https://、https:///ui）也在这里失败
        正文=值[值.find('://')+3:]
        拆分=re.split(r'[/\\]',正文,maxsplit=1)#斜杠或反斜杠切开
        权威=拆分[0] if len(拆分)>0 else ''
        if 权威=='':
            raise 网页错误(标签+' 必须在 http:// 或 https:// 之后写主机')
        if '@' in 权威:
            raise 网页错误(标签+' 不能包含凭据（@ 前的用户名或密码，含空用户）')
        #反斜杠按 WHATWG 当成路径分隔，再解析主机与端口
        结果=解析网址(值.replace('\\','/'))
        网络位置=结果.netloc
        if ('[' in 网络位置) and (']' not in 网络位置):
            raise 网页错误(标签+' 必须是绝对的 http 或 https 网址')
        主机名=结果.hostname
        if 主机名 is None or 主机名=='':
            raise 网页错误(标签+' 必须是绝对的 http 或 https 网址')
        #端口不是数字或越界时，urlparse 在这里抛 ValueError
        try:
            端口数=结果.port
        except ValueError:
            raise 网页错误(标签+' 必须是绝对的 http 或 https 网址')
        #IPv6 用压缩写法加方括号；域名沿用已经小写的 hostname
        if ':' in 主机名:
            try:
                主机文本='['+六版地址(主机名).compressed+']'
            except ValueError:
                raise 网页错误(标签+' 必须是绝对的 http 或 https 网址')
        else:
            主机文本=主机名
        #收成根网址：协议已经小写，默认端口省略，空路径按 WHATWG 至少是 /
        方案=结果.scheme
        if 端口数 is not None and ((方案=='http' and 端口数==80) or (方案=='https' and 端口数==443)):
            端口数=None
        路径=结果.path
        if 路径=='':
            路径='/'
        if not 路径.endswith('/'):
            路径=路径+'/'
        链接=方案+'://'+主机文本
        if 端口数 is not None:
            链接=链接+':'+str(端口数)
        链接=链接+路径
        return 类(链接)
