'变更请求的规范身份'
from __future__ import annotations
lazy from ...工具.标识构造 import 标识构造工具

__all__=['变更请求键工具']

class 变更请求键工具:
    '变更请求引用的规范身份'
    @staticmethod
    def 变更请求键(引用:dict)->object:
        '拼出 forge:host/owner/name#number 的小写身份'
        仓库=引用['repository']
        return 标识构造工具.标识构造(
            f"{仓库['forge']}:{仓库['host']}/{仓库['owner']}/{仓库['name']}#{引用['number']}".lower()
        )#宿主比较时忽略大小写
