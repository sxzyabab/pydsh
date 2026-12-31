'解析补丁，并把修改块应用到文本'
lazy from . import (
    异常,
    应用,
    解析,
)
lazy from .应用 import 补丁应用工具

__all__=['异常','应用','解析','补丁应用工具']
