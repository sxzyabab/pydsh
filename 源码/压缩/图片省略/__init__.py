'上下文溢出时省略最旧图片'
lazy from . import (
    异常,
    投影,
    投影消息,
    图片省略,
    选图,
)
lazy from .异常 import 图片省略错误
lazy from .投影 import 图片省略投影
lazy from .投影消息 import 图片省略改写工具
lazy from .图片省略 import 选图工具
lazy from .选图 import 图片省略插件

__all__=['图片省略插件','图片省略错误','选图工具','图片省略改写工具','图片省略投影']

default=图片省略插件
