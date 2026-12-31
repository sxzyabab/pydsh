'一次性会话全文只读模型的 SQLite 模式'
from __future__ import annotations
lazy from .异常 import 会话查询sqlite错误
__all__=[
    '会话查询sqlite应用标识',
    '会话查询sqlite模式版本',
    '会话查询sqlite错误',
    '日志模式',
]

会话查询sqlite模式版本=8
会话查询sqlite应用标识=0x44534851#防止把别的库当成这份派生索引重置
日志模式=('wal','delete','truncate','persist')
