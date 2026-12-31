'SQLite 会话检索的包元'
lazy from ..会话查询 import 会话查询默认持久检查并发,会话查询读取窗口上限
lazy from .模式 import 日志模式

__all__=[
    '包名',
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
