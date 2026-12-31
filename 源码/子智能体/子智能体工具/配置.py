'子智能体委派工具的部署配置：提供方、工具名、子体默认选项与深度策略'
from __future__ import annotations
lazy from typing import Literal
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator

__all__=['子智能体工具配置','子智能体选项','子智能体工具过滤']

深度策略=Literal['provider-managed']|int


class 子智能体选项(BaseModel):
    '传给子智能体的默认模型选项。缺席的键都不下发'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    提供方:str|None=Field(None,alias='provider',description='子会话的模型提供方')
    模型:str|None=Field(None,alias='model',description='子会话的模型')
    推理力度:str|None=Field(None,alias='reasoningEffort',description='子会话的推理力度')
    最大令牌:int|None=Field(1,alias='maxTokens',ge=1,description='子会话单次请求的生成上限')

    def 转字典(自身)->dict:
        '按线协议键交出，缺席的键不写'
        return 自身.model_dump(by_alias=True,exclude_none=True)


class 子智能体工具过滤(BaseModel):
    '子体可见工具的白名单与黑名单。两个都空时加载期拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    允许:tuple[str,...]|None=Field(None,alias='allow',description='只允许这些工具')
    禁止:tuple[str,...]|None=Field(None,alias='deny',description='禁止这些工具')

    def 转字典(自身)->dict:
        '按线协议键交出，缺席的一侧不写'
        return 自身.model_dump(by_alias=True,exclude_none=True)


class 子智能体工具配置(BaseModel):
    '委派工具的配置。provider 必填，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    提供方:str=Field(alias='provider',min_length=1,description='委托到哪个已登记的提供方')
    工具名:str=Field('subagent',alias='toolName',min_length=1,description='面向模型的工具名')
    模型选择设置:bool=Field(False,alias='modelSelectionSettings',description='是否启用宿主侧的模型选择设置')
    子体选项:子智能体选项|None=Field(None,alias='agentOptions',description='子体的默认模型选项')
    人设:str|None=Field(None,alias='persona',description='子体的人设正文')
    工具过滤:子智能体工具过滤|None=Field(None,alias='toolFilter',description='子体可见的工具过滤')
    最大深度:深度策略|None=Field(None,alias='maxDepth',description='委托深度上限，或交给提供方管理')

    @field_validator('最大深度')
    @classmethod
    def 核对深度(类,待验:object)->object:
        '整数必须非负；布尔不是整数'
        if 待验 is None or 待验=='provider-managed':
            return 待验
        if isinstance(待验,bool) or not isinstance(待验,int) or 待验<0:
            raise ValueError('maxDepth 必须是非负整数或 provider-managed')
        return 待验

    @field_validator('工具过滤')
    @classmethod
    def 核对过滤(类,待验:object)->object:
        '写了过滤却两侧都空，等于让子体看不见任何工具'
        if 待验 is None:
            return 待验
        if 待验.允许 is None and 待验.禁止 is None:
            raise ValueError('toolFilter 既没有 allow 也没有 deny，去掉该键或填上过滤')
        return 待验
