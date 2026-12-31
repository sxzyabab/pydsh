'为在链接工作树里干活的会话登记它仓库 Git 目录的写授权。授权跟着会话目录走，从不落盘'
from __future__ import annotations
lazy from . import (
    异常,
    链接工作树,
    目录授权,
)
lazy from .目录授权 import 沙盒策略git插件
lazy from .异常 import 沙盒策略git错误

__all__=['沙盒策略git插件','沙盒策略git错误']

default=目录授权.沙盒策略git插件
