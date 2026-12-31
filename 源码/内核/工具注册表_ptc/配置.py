'程序子调用并发上限。挂载与直接构造共用这一份校验，缺省沿用工具服务的默认值'
from __future__ import annotations
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ..工具 import 工具常量工具

__all__=('执行器配置',)#英文槽 Config 不进此表


class 执行器配置(BaseModel):
    '程序子调用并发上限。1 表示串行，缺席沿用工具服务的默认值'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    最大并行子调用:int=Field(
        工具常量工具.解析并行上限(None),alias='maxParallelSubCalls',ge=1,description='程序内子调用的并发上限')
