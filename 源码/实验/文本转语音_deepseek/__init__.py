'可选的 DeepSeek 云端语音合成器。每次合成都发往 /v1/tools/tts，凭证先取账号登录、再取 API 密钥'
from __future__ import annotations
lazy from . import 可用性,异常,配置,请求,文本转语音_deepseek
lazy from .异常 import 文本转语音深求错误
lazy from .文本转语音_deepseek import 文本转语音深求插件

__all__=['文本转语音深求插件','文本转语音深求错误','可用性','异常','配置','请求']

default=文本转语音深求插件
