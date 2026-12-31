lazy import os
lazy from . import (
    异常,
    模型源列表,
    模型推断,
    进程服务器,
    运行时准备,
    工作者,
)
lazy from .配置 import sensevoice配置
lazy from .识别器 import sensevoice工作者
lazy from .输入 import 语言表
lazy from .语音转写_sensevoice import 语音转写_sensevoice插件

__all__=['语音转写_sensevoice插件','sensevoice配置','异常','模型源列表','进程服务器','运行时准备']

default=语音转写_sensevoice插件
