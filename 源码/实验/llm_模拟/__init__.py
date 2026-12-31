'无密钥模拟模型路由：向 llm 注册 mock 提供方，每次调用固定回一段文本'
lazy from . import (
    异常,
    模拟,
)

lazy from .模拟 import 模拟插件
lazy from .异常 import llm模拟错误

__all__=['模拟插件','llm模拟错误']

default=模拟.模拟插件
