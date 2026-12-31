'可选的 DeepSeek 云端语音转写器。每段录音发往 /v1/tools/asr，凭证先取账号登录、再取 API 密钥'
lazy from . import (
    可用性,
    异常,
    配置,
    音频,
    请求,
    语音转写_deepseek,
)
lazy from .异常 import 语音转写深求错误
lazy from .语音转写_deepseek import 语音转写_deepseek插件

__all__=['语音转写_deepseek插件','语音转写深求错误']

default=语音转写_deepseek插件
