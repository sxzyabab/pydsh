'待办工具的部署配置：是否允许同时有多条待办在进行中'
from __future__ import annotations
lazy from pydantic import BaseModel,ConfigDict,Field

__all__=['待办配置']


class 待办配置(BaseModel):
    '待办工具的配置。并行政策必须显式给出，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    是否允许并行:bool=Field(
        alias='allowParallelInProgress',
        description='是否允许同时把多条待办标成进行中',
    )
