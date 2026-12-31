'会话命令插件的运营方配置'
from __future__ import annotations
lazy from typing import Literal
lazy from pydantic import BaseModel,ConfigDict,Field

__all__=['一天毫秒','会话命令配置']

一天毫秒=86400000


class 会话命令配置(BaseModel):
    '会话命令的运营方配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    许可范围:Literal['all','admins']=Field('all',alias='allow',description='谁能用这些命令')
    管理员:tuple[str,...]=Field((),alias='admins',description='许可范围是 admins 时被允许的发送者')
    透传命令:tuple[str,...]=Field(('compact',),alias='passthrough',description='允许转交给 dsh 的命令名')
    可重置项:tuple[str,...]=Field(('dispatcher',),alias='resettable',description='/clear 能重置哪些状态')
    语言:Literal['zh','en']=Field('zh',alias='locale',description='命令回执用的语言')
    保留毫秒:int=Field(7*一天毫秒,alias='retentionMs',ge=1,description='命令回执的保留时长')
