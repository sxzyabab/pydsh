'DeepSeek OpenAI 兼容线路的连接事实与显式解析。接口形态取自官方文档：base_url 为 https://api.deepseek.com，对话走 /chat/completions'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from typing import TYPE_CHECKING as 仅类型检查,Literal
from urllib.parse import urlparse as 解析网址
from pydantic import BaseModel,ConfigDict,Field,field_validator,model_validator
from ...凭据.凭据 import 凭证工具
from ...工具.超时 import 定时器延迟上限毫秒
from ..llm import 重试政策工具,重试政策配置
from .异常 import 深求开放线路错误
if 仅类型检查:
    from ...工具.启动环境 import 启动环境快照

__all__=(
    '默认基址','默认接口密钥环境','基址环境','默认模型列表','连接事实解析器','目录模型配置',
)

默认基址='https://api.deepseek.com'
默认接口密钥环境='DEEPSEEK_API_KEY'
基址环境='DEEPSEEK_BASE_URL'
默认上下文窗口=131072
默认最大令牌=8192
默认流空闲超时毫秒=600000

#官方文档列出的两个模型名。旧名仍可调用但已下线，不写进目录
默认模型列表=[
    {
        'id':'deepseek-flash',
        'name':'DeepSeek-V4.1-Flash',
        'contextWindow':默认上下文窗口,
        'inputModalities':['text'],
    },
    {
        'id':'deepseek-v4-pro',
        'name':'DeepSeek-V4-Pro',
        'description':'更强的智能体编码、知识与困难推理；适合复杂或质量优先任务，成本更高。',
        'contextWindow':默认上下文窗口,
        'inputModalities':['text'],
    },
]


class 目录模型配置(BaseModel):
    '一条建议模型目录条目。省略的字段在解析时按默认补齐'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    标识:str=Field(alias='id',min_length=1,description='模型标识')
    名称:str|None=Field(None,alias='name',description='展示名')
    描述:str|None=Field(None,alias='description',description='模型说明')
    上下文窗口:int|None=Field(None,alias='contextWindow',ge=1,description='上下文窗口的 token 数')
    最大令牌:int|None=Field(None,alias='maxTokens',ge=1,description='生成上限的 token 数')
    输入模态:tuple[Literal['text'],...]=Field(
        ('text',),alias='inputModalities',min_length=1,description='支持的输入模态')


class 开放线路配置(BaseModel):
    'OpenAI 兼容线路的部署配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    密钥环境:str|None=Field(None,alias='apiKeyEnv',description='保存密钥的环境变量或凭据名')
    基址:str|None=Field(None,alias='baseURL',description='接口根地址，省略读 DEEPSEEK_BASE_URL')
    思考:Literal['enabled','disabled']|None=Field(None,alias='thinking',description='是否开启思考')
    推理力度:Literal['off','low','high','max']|None=Field(
        None,alias='reasoningEffort',description='推理力度，思考关闭时只能是 off')
    最大令牌:int=Field(默认最大令牌,alias='maxTokens',ge=1,description='生成上限')
    上下文窗口:int=Field(默认上下文窗口,alias='defaultContextWindow',ge=1,description='默认上下文窗口')
    模型目录:tuple[目录模型配置,...]=Field((),alias='models',description='建议模型目录，省略用内置列表')
    流空闲超时毫秒:float=Field(
        默认流空闲超时毫秒,alias='streamIdleTimeoutMs',gt=0,le=定时器延迟上限毫秒,
        description='流空闲多久算断')
    重试政策:object=Field(None,alias='retryPolicy',description='提供方拥有的请求重试政策')

    @model_validator(mode='after')
    def 核对思考(自身)->开放线路配置:
        '关闭思考时，推理力度只能是 off'
        if 自身.思考=='disabled' and 自身.推理力度 not in (None,'off'):
            raise ValueError('thinking 关闭时 reasoningEffort 只能是 off')
        return 自身

    @field_validator('模型目录')
    @classmethod
    def 核对目录(类,待验:tuple)->tuple:
        '同一份目录里标识不能重复'
        见过=set()
        for 条目 in 待验:
            if 条目.标识 in 见过:
                raise ValueError(f'重复的目录模型 "{条目.标识}"')
            见过.add(条目.标识)
        return 待验


@数据类(frozen=True)
class 目录模型条目:
    '一条已校验的目录模型。描述与最大令牌缺席为 None，输入模态按配置顺序冻结成元组'
    标识:str
    名称:str
    描述:str|None
    上下文窗口:int
    最大令牌:int|None
    输入模态:tuple


@数据类(frozen=True)
class 思考设置:
    '连接上的思考开关与默认推理力度。两个字段都会写下，值可以是 None'
    思考:str|None
    推理力度:str|None


@数据类(frozen=True)
class 开放连接:
    '一次已校验的 OpenAI 兼容连接事实。只在本包内读写'
    接口密钥环境:str
    基址:str
    思考设置:思考设置
    最大令牌:int
    模型目录:tuple
    流空闲超时毫秒:int|float
    重试政策:object


class 连接事实解析器:
    '已校验配置到连接事实的那一步。字段约束全在 开放线路配置 上，这里只管基址与出口形态'

    @staticmethod
    def 解析模型目录(配置值:开放线路配置)->tuple:
        '把目录补全成条目；省略的目录用内置列表'
        模型列表=配置值.模型目录 if len(配置值.模型目录)>0 else tuple(
            目录模型配置.model_validate(条目) for 条目 in 默认模型列表)
        条目列表=[]
        for 模型 in 模型列表:
            名称=模型.名称 if 模型.名称 is not None else 模型.标识
            窗口=模型.上下文窗口 if 模型.上下文窗口 is not None else 配置值.上下文窗口
            条目列表.append(目录模型条目(模型.标识,名称,模型.描述,窗口,模型.最大令牌,模型.输入模态))
        return tuple(条目列表)

    @staticmethod
    def 基址(配置值:开放线路配置,环境:启动环境快照|None)->str:
        '基址优先取配置，否则读 DEEPSEEK_BASE_URL，且不能带凭证、查询或片段'
        基址=配置值.基址
        if 基址 is None or 基址=='':
            环境项=环境[基址环境] if 环境 is not None else None
            基址=环境项['value'] if 环境项 is not None and 环境项['value'] else 默认基址
        解析=解析网址(基址)
        if 解析.scheme not in ('http','https') or 解析.username or 解析.password or 解析.query or 解析.fragment:
            raise 深求开放线路错误('llm-deepseek-openai: baseURL 必须是不带凭证、查询与片段的 HTTP(S) 根')
        return 基址

    @classmethod
    def 解析(类,配置值:开放线路配置,环境:启动环境快照|None=None)->开放连接:
        '把已校验配置收成连接事实'
        密钥环境=配置值.密钥环境 if 配置值.密钥环境 is not None else 默认接口密钥环境
        return 开放连接(
            凭证工具.凭证引用(密钥环境),
            类.基址(配置值,环境),
            思考设置(配置值.思考,配置值.推理力度),
            配置值.最大令牌,
            类.解析模型目录(配置值),
            配置值.流空闲超时毫秒,
            重试政策工具.解析重试政策(配置值.重试政策,'llm-deepseek-openai: retryPolicy'),
        )


def 朴素选项(配置值:开放线路配置)->dict:
    '读出已校验配置后面的当前值，交出可再校验的字典'
    return 配置值.model_dump(by_alias=True,exclude_none=True)


def 解析适配器选项(原始配置:object,环境:启动环境快照|None=None)->开放连接:
    '从原始配置到已校验连接事实的那一次显式解析步骤'
    return 连接事实解析器.解析(开放线路配置.model_validate(原始配置),环境)
