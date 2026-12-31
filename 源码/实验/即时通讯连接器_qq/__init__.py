'即时通讯连接器的 QQ 平台：二维码机器人绑定与凭据检查'
lazy from . import (
    异常,
    选项,
    绑定,
    就绪,
    平台,
    插件,
)
lazy from .插件 import 即时通讯连接器qq插件
lazy from .异常 import 即时通讯连接器qq错误

__all__=[
    '即时通讯连接器qq插件',
    '即时通讯连接器qq错误',
]

default=插件.即时通讯连接器qq插件
