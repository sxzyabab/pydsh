'插件记录：非内核事件类型（plugin: 前缀）的写入与读取。读者不认识时按 ignorable 保留并跳过'
from __future__ import annotations
lazy import re
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..异常 import 会话错误
if 仅类型检查:
    from ..事件.信封 import 会话事件
    from .会话 import 会话

__all__=['插件记录类型规则','插件记录工具']

插件记录类型规则=re.compile(r'^plugin:[a-z0-9][a-z0-9._-]*(?:/[a-z0-9][a-z0-9._-]*)*\Z')

class 插件记录工具:
    '插件记录类型的文法判定、写入与读取'
    @staticmethod
    def 是否插件记录类型(类型:object)->bool:
        '类型名是否符合 plugin: 加小写斜杠分段'
        return isinstance(类型,str) and 插件记录类型规则.search(类型) is not None
    @staticmethod
    def 断言插件记录事件(事件:会话事件):
        '插件记录类型必须落在文法内'
        if not 插件记录工具.是否插件记录类型(事件.类型):
            raise 会话错误(f'插件记录类型 {事件.类型!r} 必须是 "plugin:" 后接小写斜杠分段')
    @staticmethod
    def 追加插件记录(会话对象:会话,类型:str,数据:dict)->int:
        '追加一条 ignorable 插件记录，返回其序号'
        return 会话对象.追加记录(类型,数据)
    @staticmethod
    def 解析插件记录(事件:会话事件)->dict|None:
        '把已提交事件读成插件记录；不是则 None'
        if not 事件.可忽略 or not 插件记录工具.是否插件记录类型(事件.类型):
            return None
        return {'type':事件.类型,'seq':事件.序号,'time':事件.时间戳,'data':事件.数据}
