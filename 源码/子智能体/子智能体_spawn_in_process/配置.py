'spawn 子智能体的部署配置：只决定登记到 subagents 的提供方名'
from __future__ import annotations
lazy from pydantic import BaseModel,ConfigDict,Field

__all__=['启动配置']

class 启动配置(BaseModel):
    'spawn 提供方的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    提供方名:str=Field('spawn',alias='providerName',description='登记到 subagents 的提供方名')
