'JSONL 会话持久化：每会话一个不可变代文件，写入经协调器记唯一游标'
from . import 格式,存储与代次,平台,提供方,异常
from .异常 import 会话已有写主错误,会话文件错误
from .存储与代次.租约 import 租约文件名,会话写租约
from .存储与代次.存储 import jsonl写者登记
from .格式.格式 import 会话目录
from .格式.zstd编解码 import 压缩zstd帧,解压zstd帧
from .提供方.jsonl持久化配置 import 配置,jsonl持久化配置,jsonl持久化配置模式
from .提供方.jsonl会话持久化 import default,包名,jsonl会话持久化

__all__=[
    '包名','配置','jsonl会话持久化','jsonl持久化配置','租约文件名','会话写租约','会话已有写主错误',
    '会话文件错误','jsonl写者登记','会话目录','压缩zstd帧','解压zstd帧',
]
