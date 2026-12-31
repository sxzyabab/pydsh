'侧栏插件。装配在 装配.py，界面组件在各自文件里'
lazy from . import (
    约定,
    异常,
    头部前置控件,
    侧栏根,
    侧栏规格,
    样式_头部前置控件,
    样式_侧栏根,
    装配,
)
lazy from .异常 import 侧栏错误
lazy from .装配 import 侧边栏界面插件

__all__=[
    '侧栏错误',
    '侧边栏界面插件',
]

default=侧边栏界面插件
