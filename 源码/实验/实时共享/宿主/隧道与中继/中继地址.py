'把公开的中继基址收成没有查询、片段和末尾斜杠的规范基址'
from __future__ import annotations
lazy from urllib.parse import urlsplit,urlunsplit
__all__=['中继地址工具']


class 中继地址工具:
    '公开中继基址的规范化'
    @staticmethod
    def 规范化中继地址(地址:str)->str:
        '去掉凭据、查询、片段和末尾斜杠。空串、相对地址和其它方案都拒绝'
        if 地址=='':
            raise RuntimeError('liveshare 的 relayUrl 不能为空')
        分段=urlsplit(地址)
        if 分段.scheme=='' or 分段.netloc=='':
            raise RuntimeError('liveshare 的 relayUrl 必须是绝对网址')
        if 分段.scheme not in ('http','https'):
            raise RuntimeError('liveshare 的 relayUrl 必须使用 http 或 https')
        if 分段.username not in (None,'') or 分段.password not in (None,''):
            raise RuntimeError('liveshare 的 relayUrl 不能包含凭据')
        路径=分段.path.rstrip('/')
        结果=urlunsplit((分段.scheme,分段.netloc,路径,'',''))
        return 结果.rstrip('/')
