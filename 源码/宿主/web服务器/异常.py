'网页服务器的失败。业务文件只抛，不自己定义异常类'
from __future__ import annotations

class 网页服务器错误(Exception):
    '绑定、路由、源地址或 TLS 材料失败'

class 网页服务器错误工具:
    '绑定地址校验失败时抛出网页服务器错误'
    @staticmethod
    def 拒绝非字面地址(值:object):
        '绑定地址不是具体的 IPv4 或 IPv6 字面量'
        raise 网页服务器错误(f'网页服务器：主机 {值!r} 不是具体的 IPv4 或 IPv6 地址字面量')
