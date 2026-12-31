'按标签记住最后看见的页和缩放'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类,field as 字段
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['pdf状态','pdf存储','pdf存储变了']

pdf存储变了='document-previews/pdf-changed'#pdf存储每次写入后广播


@数据类
class pdf状态:
    '按标签隔开的页与缩放偏好'
    按签:dict=字段(default_factory=dict)


class pdf存储:
    '最后可见页和缩放偏好按标签隔开。写入用方法，变化用 context 广播'
    def __init__(自身,上下文:上下文):
        '状态就长在存储上'
        自身.上下文=上下文
        自身.状态=pdf状态()

    def 读快照(自身)->pdf状态:
        '当前状态。两次变化之间是同一个对象'
        return 自身.状态

    def 页(自身,标签标识:object,页号:object):
        '记下所选的、从 1 起算的页'
        已有=自身.状态.按签.get(标签标识,{})
        下一=dict(已有)
        下一['page']=页号
        自身.状态.按签[标签标识]=下一
        自身.上下文.广播(pdf存储变了)

    def 缩放(自身,标签标识:object,比例:object):
        '记下缩放。还没有页则从第 1 页起'
        已有=自身.状态.按签.get(标签标识,{})
        页号=已有['page'] if 'page' in 已有 else 1
        自身.状态.按签[标签标识]={'page':页号,'zoom':比例}
        自身.上下文.广播(pdf存储变了)

    def 遗忘(自身,标签标识:object):
        '丢掉已关闭标签的偏好'
        自身.状态.按签.pop(标签标识,None)
        自身.上下文.广播(pdf存储变了)
