'远程贡献组装的宿主入口：把选定的 Cordis 事件交给网关转发'
lazy from . import 远程,远程事件,类型
lazy from .远程 import 远程事件队列源插件
lazy from .远程事件 import 远程转发事件
lazy from .类型 import 远程转发事件名

__all__=[
    '远程事件队列源插件',
    '远程转发事件','远程转发事件名',
]

default=远程事件队列源插件
