'''单次工具调用的四站：准备、派发、最终化、收尾。

四个站只依赖工具服务上的公开站方法，不碰它的内部字段，因此服务可以把
`准备 >> 派发 >> 最终化 >> 收尾` 当成一个普通值持有。站之间传的是不可变的
调用状态，每站交回一份新状态，派发车道读到的就是那一刻的快照。
'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import replace as 替换
lazy from .管线 import 站
lazy from .执行 import 已落定
lazy from ...基础设施.通用工具 import 重载运算符
if 仅类型检查:
    from .工具运行时 import 工具运行时

__all__=('调用状态','准备站','派发站','最终化站','收尾站')

@数据类(frozen=True)
class 调用状态:
    '一次工具调用穿过四站时携带的状态。执行与结果未到时为 None'
    执行输入:dict
    执行:object=None
    结果:object=None
    须后执行:bool=True

class 准备站(站):
    '第一站：铸造执行、快照参数、拒绝直呼、预执行策略、审批与守卫'
    __slots__=('服务',)

    def __init__(自身,服务:工具运行时):
        自身.服务=服务

    @重载运算符('r>>')
    @重载运算符('()')
    def 接收(自身,状态:调用状态)->调用状态:
        '跑准备，把结局写回状态'
        结局=自身.服务.准备(状态.执行输入)
        if isinstance(结局,已落定):
            return 替换(状态,执行=结局.执行,结果=结局.结果,须后执行=结局.须后执行)
        return 替换(状态,执行=结局.执行)

    def __repr__(自身)->str:
        return '准备'

class 派发站(站):
    '第二站：跑环绕派发与工具函数体，归一结局'
    __slots__=('服务',)

    def __init__(自身,服务:工具运行时):
        自身.服务=服务

    @重载运算符('r>>')
    @重载运算符('()')
    def 接收(自身,状态:调用状态)->调用状态:
        '准备已落定就不派发'
        if 状态.结果 is not None:
            return 状态
        结局=自身.服务.派发(状态.执行)
        return 替换(状态,结果=结局.结果,须后执行=结局.须后执行)

    def __repr__(自身)->str:
        return '派发'

class 最终化站(站):
    '第三站：内容投影与 tools/post-execute 决策'
    __slots__=('服务',)

    def __init__(自身,服务:工具运行时):
        自身.服务=服务

    @重载运算符('r>>')
    @重载运算符('()')
    def 接收(自身,状态:调用状态)->调用状态:
        '须后执行才跑'
        if not 状态.须后执行:
            return 状态
        return 替换(状态,结果=自身.服务.最终化(状态.执行,状态.结果))

    def __repr__(自身)->str:
        return '最终化'

class 收尾站(站):
    '第四站：物化、内容最终化与 tools/result 通知'
    __slots__=('服务',)

    def __init__(自身,服务:工具运行时):
        自身.服务=服务

    @重载运算符('r>>')
    @重载运算符('()')
    def 接收(自身,状态:调用状态)->dict:
        '交出线值'
        return 自身.服务.收尾(状态.执行,状态.结果)

    def __repr__(自身)->str:
        return '收尾'
