'主题插件。装配在 装配.py，界面组件在各自文件里'
from . import 主题设置
from . import 外观行
from . import 字号行
from . import 字体族行
from . import 字体设置组
from . import 样式
from . import 装配
from . import 异常
from . import 样式_外观行
from . import 样式_字号行
from . import 样式_字体族行
from . import 样式_字体设置组
from .主题设置 import 主题设置插件
from .装配 import 主题界面插件,主题运行时

__all__=[
    '主题设置','外观行','字号行','字体族行','字体设置组','装配','异常',
    '样式_外观行','样式_字号行','样式_字体族行','样式_字体设置组',
    '主题设置插件','主题界面插件','主题运行时',
]

default=主题界面插件
