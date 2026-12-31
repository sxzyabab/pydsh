'每个变更页签自己的范围和布局。页签记录结束才丢掉'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类,field as 字段
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['变更页签状态','变更状态','变更存储','创建变更存储','读取页签状态']


@数据类
class 变更页签状态:
    '一个变更页签的范围与布局'
    范围:str='branch'
    分栏:bool=True
    换行:bool=True
    导航修订:object=None


@数据类
class 变更状态:
    '每个变更页签一份选择。键是运行时页签标识'
    按签:dict[str,变更页签状态]=字段(default_factory=dict)


def 分支页签状态(修订:object)->变更页签状态:
    '第一次导航种下分支范围、两栏和自动换行'
    return 变更页签状态(范围='branch',分栏=True,换行=True,导航修订=修订)


def 读取页签状态(状态:变更状态,页签标识:str)->变更页签状态:
    '这一页签的选择。还没有就抛'
    页签=状态.按签.get(页签标识)
    if 页签 is None:
        raise RuntimeError('forge-panel：页签 "'+str(页签标识)+'" 没有变更状态')
    return 页签


class 变更存储:
    '变更页签的选择来源。变化用 context 广播'
    def __init__(自身,上下文:上下文):
        '状态就长在存储上'
        自身.上下文=上下文
        自身.状态=变更状态()

    def 读快照(自身)->变更状态:
        '当前状态。两次变化之间是同一个对象'
        return 自身.状态

    def 记下导航(自身,页签标识:str,修订:object):
        '第一次导航种下分支范围、两栏和自动换行'
        按签=自身.状态.按签
        已有=按签.get(页签标识)
        if 已有 is None:
            按签[页签标识]=分支页签状态(修订)
        else:
            已有.导航修订=修订
        自身.上下文.广播('forge/changes-changed')

    def 改范围(自身,页签标识:str,范围:str):
        '换本地变更的范围'
        读取页签状态(自身.状态,页签标识).范围=范围
        自身.上下文.广播('forge/changes-changed')

    def 切换分栏(自身,页签标识:str):
        '单栏和两栏互换'
        页签=读取页签状态(自身.状态,页签标识)
        页签.分栏=not 页签.分栏
        自身.上下文.广播('forge/changes-changed')

    def 切换换行(自身,页签标识:str):
        '自动换行开关'
        页签=读取页签状态(自身.状态,页签标识)
        页签.换行=not 页签.换行
        自身.上下文.广播('forge/changes-changed')

    def 忘掉(自身,页签标识:str):
        '页签记录没了就丢掉它的选择'
        自身.状态.按签.pop(页签标识,None)
        自身.上下文.广播('forge/changes-changed')


def 创建变更存储(上下文:上下文)->变更存储:
    '声明变更页签的存储。框架按会话各给一份'
    return 变更存储(上下文)
