'审阅标签的查看状态：选中文件、左右或单栏、是否换行'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类,field as 字段,replace as 替换
lazy from .异常 import 文件产出错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '审阅存储','审阅桶','审阅状态','读审阅桶',
    '变化事件','审阅变化事件',
]

变化事件='deliverables/changed'
审阅变化事件='deliverables/review-changed'


@数据类(frozen=True)
class 审阅桶:
    '''一张签的查看状态。
    split 与 wrap 缺席时为假，
    navigated 是已经采纳的导航修订，缺席为 None。'''
    下标:int=0
    左右:bool=False
    换行:bool=False
    导航修订:object=None


@数据类
class 审阅状态:
    '按签保存的查看状态'
    按签:dict[str,审阅桶]=字段(default_factory=dict)


def 读审阅桶(桶:object)->审阅桶|None:
    '快照里的桶已经是只读形状，原样交回；缺席仍是 None'
    return 桶


def 桶(状态:审阅状态,标签标识:object)->审阅桶:
    '没有这张签的桶就抛'
    if 标签标识 not in 状态.按签:
        raise 文件产出错误(
            'ui-deliverables: no review state for tab "'+str(标签标识)+'"')
    return 状态.按签[标签标识]


class 审阅存储:
    '一张签一份查看状态。变化走 context 广播'
    def __init__(自身,上下文:上下文):
        '状态长在存储上，事件名由本包持有'
        自身.上下文=上下文
        自身.状态=审阅状态()

    def 读快照(自身)->审阅状态:
        '当前状态。两次变化之间是同一个对象'
        return 自身.状态

    def 已导航(自身,标签标识:object,修订:object,下标:int):
        '第一次导航播种左右对比且不换行，之后只改下标和修订'
        状态=自身.状态
        if 标签标识 not in 状态.按签:
            状态.按签[标签标识]=审阅桶(
                下标=下标,
                左右=True,
                换行=False,
                导航修订=修订,
            )
        else:
            状态.按签[标签标识]=替换(
                状态.按签[标签标识],下标=下标,导航修订=修订)
        自身.上下文.广播(审阅变化事件)

    def 已选(自身,标签标识:object,下标:int):
        '改成另一份文件'
        状态=自身.状态
        状态.按签[标签标识]=替换(桶(状态,标签标识),下标=下标)
        自身.上下文.广播(审阅变化事件)

    def 切换左右(自身,标签标识:object):
        '单栏和左右对调'
        状态=自身.状态
        签=桶(状态,标签标识)
        状态.按签[标签标识]=替换(签,左右=签.左右 is not True)
        自身.上下文.广播(审阅变化事件)

    def 切换换行(自身,标签标识:object):
        '换行开关'
        状态=自身.状态
        签=桶(状态,标签标识)
        状态.按签[标签标识]=替换(签,换行=签.换行 is not True)
        自身.上下文.广播(审阅变化事件)

    def 遗忘(自身,标签标识:object):
        '签没了就丢掉它的桶'
        自身.状态.按签.pop(标签标识,None)
        自身.上下文.广播(审阅变化事件)
