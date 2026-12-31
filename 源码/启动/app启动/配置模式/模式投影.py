'把已声明的 Config 投影成文档片段；投影是纯静态的，不跑校验器'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from ..异常 import 启动错误
lazy from .模式识别 import 是否pydantic模式
lazy from .模式pydantic import 投影pydantic

__all__=['创建配置投影器','投影pydantic']


def 创建配置投影器()->可调用:
    '返回把一份已声明的 Config 投影成文档片段的函数'
    def 投影(根:object)->dict:
        'Config 只认 pydantic 模型类；其余形态没有可投影的东西'
        if not 是否pydantic模式(根):
            raise 启动错误('Config 不是 pydantic 模型类：'+type(根).__name__)
        return 投影pydantic(根)
    return 投影
