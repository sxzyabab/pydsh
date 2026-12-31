'遮挡已发送用户文本里可识别的凭证。只改显示，不改原文、复制和模型输入'
lazy from . import 凭证格式
lazy from . import 格式表
lazy from . import 凭证扫描器
lazy from . import 凭证掩码
lazy from . import 密钥规则
lazy from . import 密钥文本
lazy from . import 装配
lazy from .装配 import 密钥掩码界面插件

__all__=[
    '凭证格式','格式表','凭证扫描器','凭证掩码','密钥规则','密钥文本','装配',
    '密钥掩码界面插件',
]

default=密钥掩码界面插件
