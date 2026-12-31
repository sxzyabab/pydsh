'主题插件。装配在 装配.py，界面组件在各自文件里'
lazy from . import 主题设置
lazy from . import 外观行
lazy from . import 字号行
lazy from . import 字体族行
lazy from . import 字体设置组
lazy from . import 样式
lazy from . import 装配
lazy from . import 异常
lazy from . import 样式_外观行
lazy from . import 样式_字号行
lazy from . import 样式_字体族行
lazy from . import 样式_字体设置组
lazy from .主题设置 import 主题设置插件
lazy from .装配 import 主题界面插件,主题运行时

__all__=[
    '主题设置','外观行','字号行','字体族行','字体设置组','装配','异常',
    '样式_外观行','样式_字号行','样式_字体族行','样式_字体设置组',
    '主题设置插件','主题界面插件','主题运行时',
]

default=主题界面插件
