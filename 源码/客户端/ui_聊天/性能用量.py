'性能与用量档位。选择立刻生效，并与宿主已接受的设置对齐'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .聊天设置 import 默认性能用量
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['性能用量策略']


class 性能用量策略:
    '性能与用量档位。选择立刻生效，并与宿主已接受的设置对齐'
    def __init__(自身,上下文:上下文,宿主:object):
        '先订已接受值，再采纳当前快照'
        自身.上下文=上下文
        自身.宿主=宿主
        自身.模式=默认性能用量
        自身.退订=自身.上下文.configForms.订变化(自身.采纳)
        自身.采纳()

    def 读快照(自身)->str:
        '当前档位'
        return 自身.模式

    def 变了(自身):
        '一次写入广播一次'
        自身.上下文.广播('chat/performance-changed')

    def 采纳(自身):
        '宿主已接受的档位写回本地。没有值就保持现状'
        快照=自身.宿主.读描述()
        值=快照['value'] if isinstance(快照,dict) else None
        已接受=值['performanceUsage'] if isinstance(值,dict) else None
        if 已接受 is not None and 已接受!=自身.模式:
            自身.模式=已接受
            自身.变了()

    def dispose(自身):
        '拆掉已接受值的订阅'
        自身.退订()

    def setMode(自身,模式:str):
        '立刻公布选择，并把宿主写入排进队列'
        if 模式==自身.模式:
            return
        自身.模式=模式
        自身.变了()
        自身.宿主.set('performanceUsage',模式)
