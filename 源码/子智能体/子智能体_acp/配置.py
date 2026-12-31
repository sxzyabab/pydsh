'ACP 子智能体的部署配置：可执行文件、参数、权限与两处宽限'
from __future__ import annotations
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from .运行 import 默认处置eof宽限毫秒,默认处置宽限毫秒

__all__=['acp配置']


class acp配置(BaseModel):
    'ACP 提供方的配置。command 必填，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    提供方名:str=Field('acp',alias='providerName',min_length=1,description='登记到 subagents 的提供方名')
    command:str=Field(min_length=1,description='ACP 子进程的可执行文件')
    args:tuple[str,...]=Field((),alias='args',description='传给可执行文件的参数')
    permission:str=Field('reject',alias='permission',min_length=1,description='ACP 权限策略')
    env:dict[str,str]=Field(default_factory=dict,alias='env',description='传给子进程的环境变量')
    处置eof宽限毫秒:int=Field(默认处置eof宽限毫秒,alias='disposeEofGraceMs',gt=0,description='标准输入关闭后留给子体的时间')
    处置宽限毫秒:int=Field(默认处置宽限毫秒,alias='disposeGraceMs',gt=0,description='强制拆除时留给子体的时间')
