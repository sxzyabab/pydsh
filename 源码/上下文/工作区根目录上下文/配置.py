'工作区根目录上下文的部署配置：一次最多列出多少个直接子项'
from __future__ import annotations
from pydantic import BaseModel,ConfigDict,Field

__all__=['根目录配置','默认最大条目']

默认最大条目=200#一次最多列出的直接子项数


class 根目录配置(BaseModel):
    '工作区根目录上下文的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    最大条目:int=Field(
        默认最大条目,alias='maxEntries',ge=1,
        description='一次最多列出的直接子项数，超出部分只报总数',
    )
