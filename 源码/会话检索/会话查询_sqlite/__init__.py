'在优先活会话语料上用 SQLite FTS5 做全文检索的具体会话检索服务'
from . import 异常,常量,模式,查询,观察,检索数据,索引对账,检索查询,引擎
from .常量 import (
    包名,配置模式,
    会话查询sqlite路径键,
    会话查询sqlite默认页限制,
    会话查询sqlite最大页限制,
    会话查询sqlite摘要码点,
    稳定观察尝试次数,
)
from .模式 import (
    会话查询sqlite应用标识,
    会话查询sqlite模式版本,
    日志模式,打开检索数据库,
)
from .查询 import (
    FTS高亮开始,FTS高亮结束,
    SQLITE最大页限制,
    校验可移植绑定数,校验Fts5外层谓词数,
    归一化会话请求,归一化事件请求,
    构建会话Where,构建事件Where,
    引用Fts数据,清洗Fts文本,    请求指纹,生成摘要,
)
from .引擎 import Sqlite会话查询引擎
from .检索数据 import (
    检索配置,游标载荷,事件命中,会话命中,检索页,
    解析配置,错误详情,配置非法,索引已关闭,非法游标,
)
from .索引对账 import (
    头绑定,行头,观察会话,观察活会话,
    物化持久快照,相同持久快照,相同会话id集,相同头,
)
from .检索查询 import (
    分页,编码游标,解码游标,选中文档sql,选中文档参数,
)

__all__=[
    '包名','配置模式',
    'Sqlite会话查询引擎','会话查询sqlite路径键',
    '会话查询sqlite默认页限制',
    '会话查询sqlite最大页限制',
    '会话查询sqlite摘要码点',
    '会话查询sqlite应用标识',
    '会话查询sqlite模式版本',
]

default=Sqlite会话查询引擎#Cordis 插件槽
