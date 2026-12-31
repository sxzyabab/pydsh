'配置表单的描述状态字，以及一份命名空间描述。描述行是设置服务的外来字典，包内只留对象，交给组件时再生成字典'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ...配置.配置 import 命名空间描述

__all__=['就绪','不可用','表单快照']

就绪='ready'#有一份接受过的节
不可用='unavailable'#这个命名空间没有暴露给本客户端


@数据类(frozen=True)
class 表单快照:
    '''一个命名空间在界面侧的一份描述。
    状态只取 就绪 与 不可用；基线、用户层与修订在设置服务没给出时是 None。'''
    状态:str
    值:object
    基线:object
    用户:object
    修订:object
    可写:bool

    @classmethod
    def 从描述行(类,行:命名空间描述,可写:bool)->表单快照:
        '设置描述的一行转成快照。基线、用户缺席就是 None，不补默认值'
        return 类(
            状态=就绪,
            值=行.当前值,
            基线=行.基线,
            用户=行.用户,
            修订=行.修订,
            可写=可写,
        )

    @classmethod
    def 未暴露(类,可写:bool)->表单快照:
        '设置服务缺席或没登记这个命名空间时的快照'
        return 类(状态=不可用,值=None,基线=None,用户=None,修订=None,可写=可写)

    def 成描述(自身)->dict:
        '交给界面组件的描述字典。键名是组件协议，保持英文'
        return {'status':自身.状态,'value':自身.值,'base':自身.基线,
            'user':自身.用户,'revision':自身.修订,'writable':自身.可写}
