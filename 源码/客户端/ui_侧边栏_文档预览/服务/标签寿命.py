'标签关掉或插件拆掉时，放开还留着的查看状态'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['保留文档标签']

def 保留文档标签(上下文:上下文)->可调用:
    '插件拆掉时忘掉还留着的标签'
    留着={}
    def 拆光()->可调用:
        def 拆():
            for 忘掉 in list(留着.values()):
                忘掉()
        return 拆
    上下文.副作用(拆光)
    def 拿住(标签标识:object,忘掉标签:可调用):
        '记下这一标签，插件拆掉时忘掉'
        if 标签标识 in 留着:
            return
        def 忘掉():
            '忘掉这一标签'
            if 标签标识 in 留着:
                del 留着[标签标识]
            忘掉标签(标签标识)
        留着[标签标识]=忘掉
    return 拿住
