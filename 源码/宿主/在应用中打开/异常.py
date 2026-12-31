'在应用中打开主机半边的失败'
from __future__ import annotations
lazy import json

__all__=['在应用中打开错误','打开错误工具']

class 在应用中打开错误(Exception):
    '在应用中打开主机半边失败'

class 打开错误工具:
    '封闭种类走到表外时抛出'
    @staticmethod
    def 断言穷尽(值:object):
        '定位器或启动种类没有对应分支'
        raise 在应用中打开错误('unhandled open-in-app catalog kind: '+json.dumps(值,ensure_ascii=False,separators=(',',':')))#封闭并集被伪造时才到这里
