'智能体预设注册表这一行的插件配置'
from __future__ import annotations
lazy from pydantic import BaseModel,ConfigDict,Field

__all__=['预设注册表配置']


class 预设注册表配置(BaseModel):
    '部署默认与用户选定默认。default 必填，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    default:str=Field(min_length=1,description='部署默认：调用方没指名预设时用它')
    selectedDefault:str|None=Field(None,description='用户设的默认，覆盖部署默认')
