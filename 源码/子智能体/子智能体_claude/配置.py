'Claude Code 子智能体的部署配置：提供方名、权限模式与拆除宽限'
from __future__ import annotations
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from .运行 import 默认处置宽限毫秒

__all__=['claude配置']


class claude配置(BaseModel):
    'Claude Code 提供方的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    提供方名:str=Field('claude-code',alias='providerName',min_length=1,description='登记到 subagents 的提供方名')
    权限模式:str=Field('dontAsk',alias='permissionMode',min_length=1,description='子进程的 Claude Code 权限模式')
    处置宽限毫秒:int=Field(默认处置宽限毫秒,alias='disposeGraceMs',gt=0,description='强制拆除时留给子体的时间')
