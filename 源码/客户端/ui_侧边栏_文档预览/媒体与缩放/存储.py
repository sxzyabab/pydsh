'按标签记住缩放偏好'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类,field as 字段
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .类型 import 适应宽度
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['缩放状态','缩放存储','默认缩放','缩放存储变了']

默认缩放=适应宽度
缩放存储变了='document-previews/zoom-changed'#缩放存储每次写入后广播


@数据类
class 缩放状态:
    '按标签隔开的缩放偏好'
    按签:dict=字段(default_factory=dict)


class 缩放存储:
    '标签关掉前保留缩放。写入用方法，变化用 context 广播'
    def __init__(自身,上下文:上下文):
        '状态就长在存储上'
        自身.上下文=上下文
        自身.状态=缩放状态()

    def 读快照(自身)->缩放状态:
        '当前状态。两次变化之间是同一个对象'
        return 自身.状态

    def 缩放(自身,标签标识:object,偏好:object):
        '写下这一标签的偏好'
        自身.状态.按签[标签标识]=偏好
        自身.上下文.广播(缩放存储变了)

    def 遗忘(自身,标签标识:object):
        '标签没了就丢掉'
        自身.状态.按签.pop(标签标识,None)
        自身.上下文.广播(缩放存储变了)
