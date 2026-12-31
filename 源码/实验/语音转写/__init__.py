'具名语音识别器注册表'
lazy from . import (
    波形,
    类型,
    语音转写,
)
lazy from .语音转写 import 语音转写配置,语音转写,语音请求,选择补丁
lazy from .波形 import 波形工具

__all__=['语音转写配置','语音转写','波形','类型','波形工具','语音请求','选择补丁']

default=语音转写
