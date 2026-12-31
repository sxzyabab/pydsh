'从事件日志折叠最新标题'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
if 仅类型检查:
    from ....内核.会话 import 会话事件

__all__=['标题折叠工具','标题快照']


@数据类(frozen=True)
class 标题快照:
    '一次标题折叠的结果。没有 messageSeqs 时组回字典写 null'
    标题:str
    消息序号:tuple|None
    来源:object
    事件序号:int
    更新时间毫秒:int

    @classmethod
    def 从事件(类,事件:会话事件)->标题快照:
        '从一条 session/title 事件的数据块收成快照'
        数据=事件.数据
        消息序号=数据['messageSeqs'] if 'messageSeqs' in 数据 else None
        return 类(
            数据['title'],
            None if 消息序号 is None else tuple(消息序号),
            数据['source'],
            事件.序号,
            事件.时间戳,
        )

    def 转字典(自身)->dict:
        '交给别的包时按原键组回'
        消息序号=None if 自身.消息序号 is None else list(自身.消息序号)
        return {
            'title':自身.标题,
            'messageSeqs':消息序号,
            'source':自身.来源,
            'eventSeq':自身.事件序号,
            'updatedAt':自身.更新时间毫秒,
        }


class 标题折叠工具:
    '从事件日志里取最新一条标题事件'

    @staticmethod
    def 折叠(事件列表:tuple|list)->标题快照|None:
        '折叠最新已记录标题，不查可变元数据；无标题事件时返回 None'
        最近事件=None
        for 项 in 事件列表:
            if 项.类型=='session/title':
                最近事件=项
        if 最近事件 is None:
            return None
        return 标题快照.从事件(最近事件)
