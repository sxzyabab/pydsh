'DeepSeek 插件配置与完整请求局部解析'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查,Literal
lazy from urllib.parse import urlparse as 解析网址
lazy from dataclasses import dataclass as 数据类
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator,model_validator
lazy from ....凭据.凭据 import 凭证工具
lazy from ....工具.超时 import 定时器延迟上限毫秒
lazy from ...llm import 重试政策工具
lazy from .默认值 import (
    默认流空闲超时毫秒,默认上下文窗口,默认最大令牌,默认最大内联请求图字节,
    默认图片卸载字节量子,默认内联图片卸载字节量子,默认图片卸载张数量子,
    默认文件过期秒,默认文件刷新边距秒,默认文件配额清理批,默认文件接口超时毫秒,
)
lazy from ..模型与定价.模型目录 import 默认模型列表
lazy from ..模型与定价.请求定价 import 默认最大请求文件字节,默认每请求最大图片数,默认请求图最大字节,请求图硬上限字节
lazy from ..异常 import 深求配置错误#配置校验失败
if 仅类型检查:
    from ....工具.启动环境 import 启动环境快照

__all__=(
    '配置','深求配置','目录条目','公开基址','消息基址','深求配置错误',
    '默认接口密钥环境','适配器选项工具','文件政策',
)

@数据类(frozen=True)
class 文件政策:
    'Files 上传的过期秒、刷新边距与一次配额清理张数'
    过期秒:int
    刷新边距秒:int
    配额清理批:int

默认接口密钥环境='DEEPSEEK_API_KEY'
最小正数=5e-324
模型模态=('text','image')
公开基址='https://api.deepseek.com/anthropic'
消息基址=公开基址
基址环境='DEEPSEEK_BASE_URL'


class 目录条目(BaseModel):
    '一条建议模型目录条目。只保留显式给出的键，省略的字段不补 null'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    标识:str=Field(alias='id',min_length=1,description='模型标识')
    名称:str|None=Field(None,alias='name',description='展示名')
    描述:str|None=Field(None,alias='description',description='模型说明')
    上下文窗口:int|None=Field(None,alias='contextWindow',ge=1,description='上下文窗口的 token 数')
    最大令牌:int|None=Field(None,alias='maxTokens',ge=1,description='生成上限的 token 数')
    输入模态:tuple[Literal['text','image'],...]=Field(
        ('text',),alias='inputModalities',min_length=1,description='支持的输入模态，不能重复')
    图片像素预算:int|Literal['low']|None=Field(
        None,alias='imagePixelBudget',description='图片请求的像素预算，或 low 档')
    图片目标字节:int|None=Field(
        None,alias='imageTargetBytes',ge=1,le=请求图硬上限字节,
        description='单张请求图的编码字节软目标，硬上限固定 32 MiB')
    系统提示更新:Literal['in-history']|None=Field(
        None,alias='systemPromptUpdate',description='系统提示的更新方式')
    工具更新:Literal['in-history','addition-only']|None=Field(
        None,alias='toolUpdate',description='工具列表的更新方式')
    智力:Literal['低','中','高']|None=Field(None,alias='intelligence',description='智力档：低中高')
    价位:Literal['低','中','高']|None=Field(None,alias='priceTier',description='价位档：低中高')

    @field_validator('输入模态')
    @classmethod
    def 核对模态(类,待验:tuple)->tuple:
        '模态不能重复，否则下游按位置读会错位'
        if len(set(待验))!=len(待验):
            raise ValueError('inputModalities 不得包含重复项')
        return 待验

    @model_validator(mode='after')
    def 核对图片字段(自身)->目录条目:
        '只有带 image 的模型才能声明图片上限'
        if 'image' not in 自身.输入模态 and (
                自身.图片像素预算 is not None or 自身.图片目标字节 is not None):
            raise ValueError(f'仅文本的目录模型 "{自身.标识}" 不能声明图片请求上限')
        return 自身

    def 转条目(自身)->dict:
        '收成下游认的字典。显式给出的键才写；有图时软目标缺省补默认值'
        结果=自身.model_dump(by_alias=True,exclude_none=True)
        结果['inputModalities']=list(结果['inputModalities'])
        if 'image' in 自身.输入模态 and 'imageTargetBytes' not in 结果:
            结果['imageTargetBytes']=默认请求图最大字节
        return 结果


class 深求配置(BaseModel):
    'DeepSeek Messages 适配器的部署配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    密钥环境:str=Field(默认接口密钥环境,alias='apiKeyEnv',description='保存密钥的环境变量或凭据名')
    基址:str|None=Field(None,alias='baseURL',description='Messages 接口根，省略读 DEEPSEEK_BASE_URL')
    思考:Literal['enabled','disabled']|None=Field(None,alias='thinking',description='是否开启思考')
    推理力度:Literal['off','low','high','max']|None=Field(
        None,alias='reasoningEffort',description='推理力度，思考关闭时只能是 off')
    最大令牌:int=Field(默认最大令牌,alias='maxTokens',ge=1,description='生成上限')
    上下文窗口:int=Field(默认上下文窗口,alias='defaultContextWindow',ge=1,description='默认上下文窗口')
    模型目录:tuple[目录条目,...]=Field(
        (),alias='models',description='建议模型目录，省略用内置列表')
    流空闲超时毫秒:float=Field(
        默认流空闲超时毫秒,alias='streamIdleTimeoutMs',gt=0,le=定时器延迟上限毫秒,
        description='流空闲多久算断')
    请求文件字节:int=Field(
        默认最大请求文件字节,alias='maxRequestFilesBytes',ge=1,description='一次请求的文件字节上限')
    内联图字节:int=Field(
        默认最大内联请求图字节,alias='maxInlineRequestImageBytes',ge=1,
        description='内联图片的字节上限')
    每请求图片数:int=Field(
        默认每请求最大图片数,alias='maxImagesPerRequest',ge=1,description='一次请求最多几张图')
    图片卸载字节量子:int=Field(
        默认图片卸载字节量子,alias='imageOffloadByteQuantum',ge=1,description='图片卸载的字节粒度')
    内联卸载字节量子:int=Field(
        默认内联图片卸载字节量子,alias='inlineImageOffloadByteQuantum',ge=1,
        description='内联图片卸载的字节粒度')
    图片卸载张数量子:int=Field(
        默认图片卸载张数量子,alias='imageOffloadCountQuantum',ge=1,description='图片卸载的张数粒度')
    文件接口超时毫秒:float=Field(
        默认文件接口超时毫秒,alias='filesApiTimeoutMs',gt=0,le=定时器延迟上限毫秒,
        description='文件接口的墙钟上限')
    文件过期秒:int=Field(
        默认文件过期秒,alias='fileExpiresAfterSeconds',ge=3600,le=2592000,
        description='上传文件的过期秒数')
    刷新边距秒:int=Field(
        默认文件刷新边距秒,alias='fileRefreshMarginSeconds',ge=0,description='过期前多久刷新')
    配额清理批:int=Field(
        默认文件配额清理批,alias='fileQuotaCleanupBatch',ge=1,le=1000,description='一次配额清理几张')
    重试政策:object=Field(None,alias='retryPolicy',description='提供方拥有的请求重试政策')

    @model_validator(mode='after')
    def 核对组合(自身)->深求配置:
        '思考关闭时力度只能是 off；各量子不得超过对应上限；刷新边距要小于过期秒'
        if 自身.思考=='disabled' and 自身.推理力度 not in (None,'off'):
            raise ValueError('thinking 关闭时，reasoningEffort 只能配置为 "off"')
        if 自身.图片卸载字节量子>自身.请求文件字节:
            raise ValueError('imageOffloadByteQuantum 不得超过 maxRequestFilesBytes')
        if 自身.内联卸载字节量子>自身.内联图字节:
            raise ValueError('inlineImageOffloadByteQuantum 不得超过 maxInlineRequestImageBytes')
        if 自身.图片卸载张数量子>自身.每请求图片数:
            raise ValueError('imageOffloadCountQuantum 不得超过 maxImagesPerRequest')
        if 自身.刷新边距秒>=自身.文件过期秒:
            raise ValueError('fileRefreshMarginSeconds 必须是小于 fileExpiresAfterSeconds 的非负整数')
        return 自身

    @field_validator('模型目录')
    @classmethod
    def 核对目录(类,待验:tuple)->tuple:
        '同一份目录里标识不能重复'
        见过=set()
        for 条目 in 待验:
            if 条目.标识 in 见过:
                raise ValueError(f'目录模型重复 "{条目.标识}"')
            见过.add(条目.标识)
        return 待验


class 适配器选项校验器:
    '已校验配置到连接事实的那一步。字段约束全在 深求配置 上，这里只管基址与出口形态'

    @staticmethod
    def 基址(配置值:深求配置,环境:启动环境快照|None)->str:
        '基址优先用配置，否则读 DEEPSEEK_BASE_URL，且不能带凭证、查询或片段'
        基址=配置值.基址
        if 基址 is None:
            环境项=环境[基址环境] if 环境 is not None else None
            基址=环境项['value'] if 环境项 is not None else 公开基址
        解析=解析网址(基址)
        if 解析.scheme not in ('http','https') or 解析.username or 解析.password or 解析.query or 解析.fragment:
            raise 深求配置错误('llm-deepseek: Messages 的 baseURL 必须是不带凭证、查询或片段的 HTTP(S) 根')
        return 基址

    @classmethod
    def 解析(类,配置值:深求配置,环境:启动环境快照|None=None)->dict:
        '把已校验配置收成连接事实。省略的目录模型用内置列表'
        目录=配置值.模型目录 if len(配置值.模型目录)>0 else tuple(
            目录条目.model_validate(条目) for 条目 in 默认模型列表)
        return {
            'apiKeyEnv':凭证工具.凭证引用(配置值.密钥环境),
            'baseURL':类.基址(配置值,环境),
            'defaults':{
                'thinking':配置值.思考,
                'reasoningEffort':配置值.推理力度,
            },
            'maxTokens':配置值.最大令牌,
            'defaultContextWindow':配置值.上下文窗口,
            'models':[条目.转条目() for 条目 in 目录],
            'streamIdleTimeoutMs':配置值.流空闲超时毫秒,
            'maxRequestFilesBytes':配置值.请求文件字节,
            'maxInlineRequestImageBytes':配置值.内联图字节,
            'maxImagesPerRequest':配置值.每请求图片数,
            'imageOffloadByteQuantum':配置值.图片卸载字节量子,
            'inlineImageOffloadByteQuantum':配置值.内联卸载字节量子,
            'imageOffloadCountQuantum':配置值.图片卸载张数量子,
            'filesApiTimeoutMs':配置值.文件接口超时毫秒,
            'filePolicy':文件政策(配置值.文件过期秒,配置值.刷新边距秒,配置值.配额清理批),
            'retryPolicy':重试政策工具.解析重试政策(
                配置值.重试政策,'llm-deepseek: retryPolicy'),
        }


class 适配器选项工具:
    '已校验配置到可再校验字典，以及到连接事实的解析'
    @staticmethod
    def 朴素选项(配置值:深求配置)->dict:
        '读出已校验配置后面的当前值，交出可再校验的字典'
        return 配置值.model_dump(by_alias=True,exclude_none=True)

    @staticmethod
    def 解析适配器选项(原始配置:object,环境:启动环境快照|None=None)->dict:
        '从原始配置到已校验连接事实的那一次显式解析步骤'
        return 适配器选项校验器.解析(深求配置.model_validate(原始配置),环境)


配置=深求配置#Cordis Config 槽
