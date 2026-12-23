'脚本域错误：一次脚本环境操作失败时抛出'
from __future__ import annotations

__all__=['脚本域错误']


class 脚本域错误(Exception):
    '一次脚本环境操作失败。阶段、环境标识和可选的脚本地址留在属性上'
    def __init__(自身,阶段:str,域标识:object,消息:str,网址:object=None,原因:object=None):
        '消息给调用方看。原因只留在本进程'
        super().__init__(消息)
        自身.name='ScriptRealmError'
        自身.stage=阶段
        自身.realmId=域标识
        if 网址 is not None:
            自身.url=网址
        if 原因 is not None:
            自身.__cause__=原因
