'SQLite 会话检索的包元与配置模式'
from ...依赖.schemastery import 字典字段,字符串字段,枚举字段,整数字段
from ..会话查询 import 会话查询默认持久检查并发,会话查询读取窗口上限
from .模式 import 日志模式

__all__=[
    '包名','配置模式',
    '会话查询sqlite路径键',
    '会话查询sqlite默认页限制',
    '会话查询sqlite最大页限制',
    '会话查询sqlite摘要码点',
    '稳定观察尝试次数',
]

包名='@deepseek-ai/dsh-session-query-sqlite'
会话查询sqlite路径键='launcherSessionQueryPath'#启动器写入索引路径时用的键
会话查询sqlite默认页限制=20
会话查询sqlite最大页限制=100
会话查询sqlite摘要码点=240
稳定观察尝试次数=2

配置模式=字典字段(字典结构={
    'path':字符串字段(),
    'openAt':枚举字段('startup','first-search','never',默认值='startup'),
    'journalMode':枚举字段(*日志模式,默认值='wal'),
    'defaultLimit':整数字段(默认值=会话查询sqlite默认页限制),
    'maxLimit':整数字段(默认值=会话查询sqlite最大页限制),
    'snippetChars':整数字段(默认值=会话查询sqlite摘要码点),
    'readWindowMax':整数字段(默认值=会话查询读取窗口上限),
    'persistedInspectConcurrency':整数字段(默认值=会话查询默认持久检查并发),
})
