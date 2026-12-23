'会话节点定义、匹配和视图快照的字段约定。运行时值是带这些英文键的字典'
from __future__ import annotations

__all__=['会话键工具']


class 会话键工具:
    '上下文键的构造'

    @staticmethod
    def 上下文键(种类:str,标识:str)->str:
        '一种定义本地业务标识的稳定键，避免不同种类撞车'
        return str(len(种类))+':'+种类+标识

