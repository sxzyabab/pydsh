'用固定策略代替人工审批，逐个审查待执行的工具调用'
from . import (
    异常,
    快照,
    自动审查,
)
from .自动审查 import 自动审查插件
from .异常 import 审查错误

__all__=['自动审查插件','审查错误']

default=自动审查插件
