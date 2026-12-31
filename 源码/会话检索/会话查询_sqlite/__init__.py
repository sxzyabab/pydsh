'在优先活会话语料上用 SQLite FTS5 做全文检索的具体会话检索服务'
lazy from . import 异常,常量,模式,查询,观察,检索数据,索引对账,检索查询,引擎
lazy from .常量 import (
    包名,
    会话查询sqlite路径键,
    会话查询sqlite默认页限制,
    会话查询sqlite最大页限制,
    会话查询sqlite摘要码点,
    稳定观察尝试次数,
)
lazy from .模式 import (
    会话查询sqlite应用标识,
    会话查询sqlite模式版本,
    日志模式,
)
lazy from .查询 import (
    FTS高亮开始,FTS高亮结束,
    SQLITE最大页限制,
    检索查询工具,
)
lazy from .引擎 import Sqlite会话查询引擎
lazy from .检索数据 import (
    检索配置,游标载荷,事件命中,会话命中,检索页,
    检索数据工具,配置非法,
)
lazy from .索引对账 import (
    索引对账工具,
)
lazy from .检索查询 import (
    检索查询包装工具,
)

__all__=[
    '包名','检索配置',
    'Sqlite会话查询引擎','会话查询sqlite路径键',
    '会话查询sqlite默认页限制',
    '会话查询sqlite最大页限制',
    '会话查询sqlite摘要码点',
    '会话查询sqlite应用标识',
    '会话查询sqlite模式版本',
]

default=Sqlite会话查询引擎#Cordis 插件槽
