'JSONL 会话持久化：每会话一个不可变代文件，写入经协调器记唯一游标'
lazy from . import 格式,存储与代次,平台,提供方,异常
lazy from .异常 import 会话已有写主错误,会话文件错误
lazy from .存储与代次.租约 import 租约文件名,会话写租约
lazy from .存储与代次.存储 import jsonl写者登记
lazy from .格式.格式 import 产物路径工具
lazy from .格式.zstd编解码 import 帧工具
lazy from .提供方.jsonl持久化配置 import jsonl持久化配置
lazy from .提供方.jsonl会话持久化 import default,包名,jsonl会话持久化,jsonl删除预留

__all__=[
    '包名','jsonl会话持久化','jsonl持久化配置','租约文件名','会话写租约','会话已有写主错误',
    '会话文件错误','jsonl写者登记','产物路径工具','帧工具','jsonl删除预留',
]
