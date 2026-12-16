'具名语音识别器注册表'
from . import (
    波形,
    类型,
)
from .语音转写 import 配置,语音转写
from .波形 import 校验波形

__all__=['配置','语音转写','波形','类型','校验波形']

default=语音转写
