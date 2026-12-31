'提供方拥有的请求重试政策配置与解析'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import Annotated,Literal
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator,model_validator
lazy from ....工具.超时 import 定时器延迟上限毫秒
lazy from ..异常 import 空响应码,重试政策错误

__all__=(
    '重试政策错误','默认最大重试次数','默认初始延迟毫秒','默认最大延迟毫秒','默认抖动比例',
    '定时器延迟上限毫秒','默认可重试码','退避配置','普通政策配置','始终政策配置',
    '重试政策配置','重试政策工具','普通重试政策','始终重试政策',
)

默认最大重试次数=5
默认初始延迟毫秒=500
默认最大延迟毫秒=10000
默认抖动比例=0.1
默认可重试码=(空响应码,'RATE_LIMIT','SERVER','TIMEOUT','TRANSPORT')


class 退避配置(BaseModel):
    '重试退避的三个数。缺席的键取默认值'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    初始延迟毫秒:float=Field(
        默认初始延迟毫秒,alias='initialDelayMs',gt=0,le=定时器延迟上限毫秒,
        description='第一次重试前等多久')
    最大延迟毫秒:float=Field(
        默认最大延迟毫秒,alias='maxDelayMs',gt=0,le=定时器延迟上限毫秒,
        description='退避的间隔上限')
    抖动比例:float=Field(
        默认抖动比例,alias='jitterRatio',ge=0,le=1,description='每次间隔按这个比例正负抖动')

    @model_validator(mode='after')
    def 核对上下限(自身)->退避配置:
        '初始延迟不能超过上限，否则第一次就退到上限'
        if 自身.初始延迟毫秒>自身.最大延迟毫秒:
            raise ValueError('initialDelayMs 必须小于或等于 maxDelayMs')
        return 自身


class 普通政策配置(BaseModel):
    '命中失败码后按次数与退避重试'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    模式:Literal['normal']=Field('normal',alias='mode',description='政策形态')
    最大重试次数:int=Field(
        默认最大重试次数,alias='maxRetries',ge=0,description='最多重试几次')
    可重试码:tuple[str,...]=Field(
        默认可重试码,alias='retryableCodes',min_length=1,description='命中这些失败码才重试')
    退避:退避配置=Field(default_factory=退避配置,alias='backoff',description='退避参数')

    @field_validator('可重试码')
    @classmethod
    def 核对可重试码(类,待验:tuple)->tuple:
        '每项非空，且不能重复'
        for 错误码 in 待验:
            if len(错误码)==0:
                raise ValueError('retryableCodes 只能包含非空字符串')
        if len(set(待验))!=len(待验):
            raise ValueError('retryableCodes 不能有重复')
        return 待验


class 始终政策配置(BaseModel):
    '不看失败码，任何失败都按退避继续'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    模式:Literal['always']=Field(alias='mode',description='政策形态')
    退避:退避配置=Field(default_factory=退避配置,alias='backoff',description='退避参数')


重试政策配置=Annotated[普通政策配置|始终政策配置,Field(discriminator='模式')]


@数据类(frozen=True)
class 普通重试政策:
    '命中失败码后，按次数和退避重试'
    最大重试次数:int
    可重试码:tuple
    初始延迟毫秒:float
    最大延迟毫秒:float
    抖动比例:float

    def 可重试(自身,失败码:str)->bool:
        '失败码是否在可重试码集合里'
        return 失败码 in 自身.可重试码


@数据类(frozen=True)
class 始终重试政策:
    '不看失败码，按退避继续'
    初始延迟毫秒:float
    最大延迟毫秒:float
    抖动比例:float

    def 可重试(自身,失败码:str)->bool:
        '始终政策不看失败码，任何失败都进入重试判断'
        return True


class 重试政策校验器:
    '按 mode 判别字段选分支，再交给对应的模型'

    @staticmethod
    def 按判别字段(配置:object)->普通政策配置|始终政策配置:
        'mode 缺省按 normal 读，与原来一致'
        if not isinstance(配置,dict):
            raise ValueError('重试政策必须是对象')
        模式值=配置.get('mode','normal')
        if 模式值=='normal':
            return 普通政策配置.model_validate(配置)
        if 模式值=='always':
            return 始终政策配置.model_validate(配置)
        raise ValueError('mode 必须是 "normal" 或 "always"')


class 重试政策工具:
    '提供方重试政策配置的校验与解析'

    @staticmethod
    def 解析重试政策(配置:object,路径:str)->普通重试政策|始终重试政策:
        '校验、填默认，返回一份不可改的重试政策'
        if 配置 is None:
            已校验=普通政策配置()
        else:
            try:
                已校验=重试政策校验器.按判别字段(配置)
            except Exception as 错误:
                raise 重试政策错误(f'{路径}：{错误}') from None
        if isinstance(已校验,普通政策配置):
            return 普通重试政策(
                已校验.最大重试次数,已校验.可重试码,
                已校验.退避.初始延迟毫秒,已校验.退避.最大延迟毫秒,已校验.退避.抖动比例,
            )
        return 始终重试政策(
            已校验.退避.初始延迟毫秒,已校验.退避.最大延迟毫秒,已校验.退避.抖动比例,
        )

