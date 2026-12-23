'上下文溢出时省略最旧图片'
from . import (
    异常,
    投影,
    投影消息,
    图片省略,
    选图,
)
from .异常 import 图片省略错误
from .投影 import 图片省略投影
from .投影消息 import 图片省略改写工具
from .图片省略 import 选图工具
from .选图 import 图片省略插件

__all__=['图片省略插件','图片省略错误','选图工具','图片省略改写工具','图片省略投影']

default=图片省略插件
