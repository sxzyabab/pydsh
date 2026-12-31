'Cua 驱动 MCP 的部署配置：命令、参数、重连策略与工具调用超时'
from __future__ import annotations
lazy from pydantic import BaseModel,ConfigDict,Field

__all__=['驱动mcp配置','重连配置']


class 重连配置(BaseModel):
    'MCP 连接的重连策略。缺席的键都不下发'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    启用:bool|None=Field(None,alias='enabled',description='是否自动重连')
    初始延迟毫秒:int|None=Field(None,alias='initialDelayMs',ge=1,description='首次重连前等多久')
    最大延迟毫秒:int|None=Field(None,alias='maxDelayMs',ge=1,description='两次重连之间的上限')
    最大尝试:int|None=Field(None,alias='maxAttempts',ge=1,description='最多重连几次')


class 驱动mcp配置(BaseModel):
    'Cua 驱动 MCP 的连接设置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    command:str=Field('cua-driver',min_length=1,description='驱动可执行文件')
    args:tuple[str,...]=Field(('mcp',),description='传给可执行文件的参数')
    toolCallTimeoutMs:int|None=Field(None,ge=1,description='一次工具调用的超时')
    reconnect:重连配置|None=Field(None,description='重连策略')
