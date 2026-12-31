'工作步骤展示与收起时机。两份都落在同一份宿主设置上'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .聊天设置 import (
    折叠时机字段,
    默认折叠时机,
    默认转录视图模式,
    遗留转录视图模式,
    遗留展开转录视图模式,
    转录视图字段,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['转录视图策略']


class 转录视图策略:
    '工作步骤展示和收起时机。两份都落在同一份宿主设置上'
    def __init__(自身,上下文:上下文,宿主:object,默认模式:str=默认转录视图模式):
        '先有客户端默认，再采纳宿主已经接受的值'
        自身.上下文=上下文
        自身.宿主=宿主
        自身.默认模式=默认模式
        自身.模式=默认模式
        自身.收起时机=默认折叠时机
        自身.退订=自身.上下文.configForms.订变化(自身.采纳)
        自身.采纳()

    def 读模式(自身)->str:
        '当前展示档'
        return 自身.模式

    def 读折叠时机(自身)->str:
        '当前收起时机'
        return 自身.收起时机

    def 变了(自身):
        '一次写入广播一次'
        自身.上下文.广播('chat/transcript-changed')

    def dispose(自身):
        '拆掉已接受值的订阅'
        自身.退订()

    def setMode(自身,模式:str):
        '公布并持久化用户选的展示档'
        if 自身.模式==模式:
            return
        自身.模式=模式
        自身.变了()
        自身.宿主.set(转录视图字段,模式)

    def setCollapseTiming(自身,时机:str):
        '公布并持久化收起时机，不改展示档'
        if 自身.收起时机==时机:
            return
        自身.收起时机=时机
        自身.变了()
        自身.宿主.set(折叠时机字段,时机)

    def 采纳(自身):
        '把最新已接受的宿主分区读进来，不写回去'
        快照=自身.宿主.读描述()
        分区=快照['value'] if isinstance(快照,dict) else None
        if 分区 is None:
            return
        已存=分区.get('transcriptView') if isinstance(分区,dict) else None
        if 已存==遗留转录视图模式 or 已存==遗留展开转录视图模式:
            模式='detailed'
        elif 已存 is None:
            模式=自身.默认模式
        else:
            模式=已存
        变了=False
        if 自身.模式!=模式:
            自身.模式=模式
            变了=True
        时机=分区.get('collapseTiming') if isinstance(分区,dict) else None
        if 时机 is None:
            时机=默认折叠时机
        if 自身.收起时机!=时机:
            自身.收起时机=时机
            变了=True
        if 变了:
            自身.变了()
