'oar 委派工具的部署配置：运行时别名表与面向模型的工具名'
from __future__ import annotations
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator

__all__=['oar配置']


class oar配置(BaseModel):
    'oar 委派工具的配置。providers 至少一项，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    提供方表:dict[str,str]=Field(
        alias='providers',min_length=1,
        description='面向模型的运行时别名到已登记提供方名的映射',
    )
    工具名:str=Field('subagent_oar',alias='toolName',min_length=1,description='面向模型的工具名')

    @field_validator('提供方表')
    @classmethod
    def 核对提供方表(类,待验:dict)->dict:
        '别名与提供方名都不能为空或只有空白'
        for 别名,提供方名 in 待验.items():
            if len(别名.strip())==0 or len(提供方名)==0:
                raise ValueError('providers 的别名与提供方名都不能为空')
        return 待验
