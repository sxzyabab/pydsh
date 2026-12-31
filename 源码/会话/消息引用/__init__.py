'选区引用：规则与解码在包根，浏览器半边在 客户端插件'
lazy from . import 引用文本,引用规则,ui_已引用用户文本,客户端插件
lazy from .引用规则 import 判断可引用,引用规则
lazy from .ui_已引用用户文本 import 已引用用户文本
lazy from .客户端插件 import 消息引用插件

__all__=[
    '消息引用插件','引用规则','判断可引用','已引用用户文本',
]

default=消息引用插件
