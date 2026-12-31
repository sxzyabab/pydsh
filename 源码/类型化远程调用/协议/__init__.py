'类型化远程调用的协议契约包。远程载荷保持线协议键名，进程内标记用 frozen 数据类'
from __future__ import annotations
lazy from . import (
    json值,
    主体,
    拥有值,
    异常,
    远程信息,
    远程制品,
    远程访问,
    线模式,
)
lazy from .json值 import 远程json工具
lazy from .主体 import 调用主体工具
lazy from .拥有值 import 协议拥有值标记,协议拥有值
lazy from .异常 import 远程错误,查找策略失败,协议消息错误,远程错误工具
lazy from .线模式 import 线模式校验
lazy from .远程信息 import 远程信息,远程信息工具
lazy from .远程制品 import (
    远程标记工具,
    远程服务,
    透传模式,
    描述符构造工具,
)
lazy from .远程访问 import 远程访问资源工具

__all__=[
    '远程标记工具','远程服务','远程错误','查找策略失败','协议消息错误','远程错误工具',
    '远程json工具','调用主体工具','协议拥有值','协议拥有值标记',
    '远程信息','远程信息工具','透传模式','描述符构造工具','远程访问资源工具',
    '线模式校验',
]
