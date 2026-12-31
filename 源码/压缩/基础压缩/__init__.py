'轻量压缩后端'
lazy from . import (
    异常,
    摘要器,
    区间,
    配置,
    基础压缩,
)
lazy from .基础压缩 import 基础压缩插件
lazy from .异常 import 基础压缩错误,目标压力配置错误
lazy from .区间 import 表面压缩事务,压缩事务结果
lazy from .摘要器 import 摘要工具

__all__=[
    '基础压缩插件','基础压缩错误',
    '目标压力配置错误','表面压缩事务','压缩事务结果','摘要工具',
]

default=基础压缩插件
