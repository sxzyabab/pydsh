'会话外壳和页眉共用的每会话存储'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类,field as 字段
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..草稿 import 草稿 as 草稿值
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['会话草稿状态','会话存储']


@数据类
class 会话草稿状态:
    '一份会话的草稿与视图选择。三样都由界面写入，所以不冻结'
    草稿:草稿值=字段(default_factory=草稿值)
    视图:object=None
    视图请求:object=None


class 会话存储:
    '草稿持久化和视图选择。变化用 context 广播'
    def __init__(自身,上下文:上下文):
        '空草稿，没有选视图'
        自身.上下文=上下文
        自身.状态=会话草稿状态()

    def 读快照(自身)->会话草稿状态:
        '当前状态。两次变化之间是同一个对象'
        return 自身.状态

    def 变了(自身):
        '一次写入广播一次'
        自身.上下文.广播('conversation/changed')

    def 设草稿(自身,草稿值:草稿值):
        '整份草稿替换'
        自身.状态.草稿=草稿值
        自身.变了()

    def 设视图(自身,视图:object):
        '只换视图'
        自身.状态.视图=视图
        自身.变了()

    def 打开视图(自身,视图:object,焦点:object):
        '同时写下视图和这次焦点请求'
        自身.状态.视图=视图
        自身.状态.视图请求={'view':视图,'focus':焦点}
        自身.变了()

    def 完成视图请求(自身):
        '焦点请求已经处理'
        自身.状态.视图请求=None
        自身.变了()
