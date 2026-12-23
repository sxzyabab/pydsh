'宿主侧共享类型化远程调用运行时注册表'
from __future__ import annotations
from . import (
    服务,
    异常,
    注册表键,
    描述符仓,
    各仓,
)
from .服务 import (
    拼模式键,
    拼包面键,
    拼端点,
    类型化远程调用注册表,
)

__all__=[
    '拼模式键','拼包面键','拼端点','类型化远程调用注册表',
]

default=类型化远程调用注册表
