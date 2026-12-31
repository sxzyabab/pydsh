'代码托管会话的部署配置：一次分支查找的截止'
from __future__ import annotations
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...工具.超时 import 定时器延迟上限毫秒

__all__=['会话发现配置','默认发现超时毫秒']

默认发现超时毫秒=30000


class 会话发现配置(BaseModel):
    '代码托管会话的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    发现超时毫秒:int=Field(
        默认发现超时毫秒,alias='discoveryTimeoutMs',gt=0,le=定时器延迟上限毫秒,
        description='一次分支查找的墙钟上限',
    )
