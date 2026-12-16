'cordis 面板插件'
from . import (
    入口,
    ui_准备行,
    ui_构件,
    卡片模型,
    ui_定义行,
    ui_动作行,
    状态,
    槽位,
    ui_运行行,
    ui_面板,
    样式_定义行,
    样式_运行行,
    样式_面板,
)
from .ui_cordis import 面板插件

__all__=[
    '面板插件','入口','ui_准备行','卡片模型','ui_定义行','ui_动作行','状态','槽位','ui_运行行','ui_面板','ui_cordis',
]

default=面板插件
