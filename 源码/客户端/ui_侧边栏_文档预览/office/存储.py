'已加载的 Office 预览在正文重挂后仍留着，直到重载或标签关闭'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类,field as 字段
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['Office状态','Office存储','办公存储变了']

办公存储变了='document-previews/office-changed'#Office存储每次写入后广播


@数据类
class Office状态:
    '按标签隔开的转换结果'
    按签:dict=字段(default_factory=dict)


class Office存储:
    '在会话内按标签保留 Office 内容。写入用方法，变化用 context 广播'
    def __init__(自身,上下文:上下文):
        '状态就长在存储上'
        自身.上下文=上下文
        自身.状态=Office状态()

    def 读快照(自身)->Office状态:
        '当前状态。两次变化之间是同一个对象'
        return 自身.状态

    def 加载中(自身,标签标识:object,修订:object):
        '开始这一修订'
        自身.状态.按签[标签标识]={'revision':修订}
        自身.上下文.广播(办公存储变了)

    def 完成(自身,标签标识:object,修订:object,文件:object):
        '这一修订的 PDF 字节'
        自身.状态.按签[标签标识]={'revision':修订,'file':文件}
        自身.上下文.广播(办公存储变了)

    def 失败(自身,标签标识:object,修订:object,失败信息:object):
        '这一修订的失败'
        自身.状态.按签[标签标识]={'revision':修订,'failure':失败信息}
        自身.上下文.广播(办公存储变了)

    def 遗忘(自身,标签标识:object):
        '标签关了就丢掉'
        自身.状态.按签.pop(标签标识,None)
        自身.上下文.广播(办公存储变了)
