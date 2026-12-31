'索引源网址的校验；设置索引与每次读取共用'
from __future__ import annotations
lazy import re
lazy from urllib.parse import urlparse
lazy from ..异常 import 插件市场错误

__all__=['索引网址工具']

class 索引网址工具:
    '索引源网址的拒绝、序列化与规范化'
    @staticmethod
    def 拒绝(理由:str,说明:str):
        'plugin-market/invalid-index-url；说明原样上报'
        raise 插件市场错误(说明+' (plugin-market/invalid-index-url: '+理由+')')

    @staticmethod
    def 序列化网址(解析:object)->str:
        '对齐 URL.href：小写主机、空路径补斜杠、默认端口省略'
        主机=解析.hostname.lower() if isinstance(解析.hostname,str) else ''
        if ':' in 主机:#IPv6
            主机='['+主机+']'
        端口=解析.port
        if 端口 is not None and not ((解析.scheme=='https' and 端口==443) or (解析.scheme=='http' and 端口==80)):
            主机=f'{主机}:{端口}'
        路径=解析.path if 解析.path else '/'
        查询='' if 解析.query=='' else '?'+解析.query
        return 解析.scheme+'://'+主机+路径+查询

    @staticmethod
    def 规范化索引网址(文本:str)->str:
        '校验并收成规范形式。只接受不带凭据、不带片段的 http(s)'
        修剪=文本.strip()
        解析=urlparse(修剪)
        if 解析.scheme=='' or 解析.netloc=='':
            索引网址工具.拒绝('not-absolute','不是绝对 URL：'+文本)
        if 解析.scheme!='https' and 解析.scheme!='http':
            索引网址工具.拒绝('scheme','索引 URL 使用 http 或 https：'+文本)
        if (解析.username not in (None,'') or 解析.password not in (None,'') or 解析.fragment!=''
                or '#' in 修剪):
            索引网址工具.拒绝('credentials-or-fragment','索引 URL 不带凭证或片段：'+文本)
        if re.search(r'\s',修剪) is not None:#空白与缺少方案用同一拒绝码
            索引网址工具.拒绝('not-absolute','不是绝对 URL：'+文本)
        return 索引网址工具.序列化网址(解析)
