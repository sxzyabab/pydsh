'平台给出的页面能不能交给浏览器打开：HTTPS 一律放行，HTTP 只放行回环主机'
from __future__ import annotations
lazy from urllib.parse import urlsplit as 拆分地址

__all__=['页面链接工具']


class 页面链接工具:
    '平台链接可打开性的唯一判定处'
    回环主机表=('127.0.0.1','localhost','::1')

    @staticmethod
    def 可打开页面(地址:object)->bool:
        '能解析成 HTTPS，或解析成回环主机上的 HTTP 时才算可以打开。其余值一律不行'
        if not isinstance(地址,str) or 地址=='':
            return False
        拆开=拆分地址(地址)
        if 拆开.scheme=='https':
            return True
        if 拆开.scheme!='http':
            return False
        return 拆开.hostname in 页面链接工具.回环主机表
