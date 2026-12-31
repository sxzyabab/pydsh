'pi-ai 适配器的配置模式与提供方配置校验'
from __future__ import annotations
lazy import math
lazy from dataclasses import dataclass as 数据类
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from .. import llm
lazy from ...凭据.凭据 import 凭证工具
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy from .异常 import 配置错误,目录错误
lazy from .目录 import (
    模态列表,
    受支持思考格式,
    思考档位列表,
    目录路由请求,
    目录工具,
)
lazy from .提供方 import 派提供方工具,路由规格
lazy from ...配置.配置 import json工具

__all__=(#仅中文公开名
    '默认流空闲超时毫秒','默认上下文窗口','默认最大输出','默认输入',
    '默认最大请求图字节','默认请求图像素预算','默认请求图最大字节',
    '兼容配置','模型配置','模型目录项','路由配置','pi适配器配置','配置表解析工具',
    '已解析路由','路由表',
)

默认流空闲超时毫秒=300000
默认上下文窗口=262144
默认最大输出=32768
默认输入=('text',)
默认最大请求图字节=20*1024*1024#按 base64 载荷计
默认请求图像素预算=2048*2048
默认请求图最大字节=1024*1024

class 兼容配置(BaseModel):
    '提供方的兼容开关'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    思考格式:str=Field(alias='thinkingFormat',description='思考块在线上怎么拼')
    支持推理力度:bool|None=Field(None,alias='supportsReasoningEffort',description='是否支持推理力度')


class 模型配置(BaseModel):
    '一条模型目录条目'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    名称:str|None=Field(None,alias='name',description='展示名')
    上下文窗口:int|None=Field(None,alias='contextWindow',ge=1,description='上下文窗口')
    最大令牌:int|None=Field(None,alias='maxTokens',ge=1,description='生成上限')
    输入:tuple[str,...]|None=Field(None,alias='input',description='支持的输入模态')
    推理力度表:bool|dict|None=Field(None,alias='reasoningEfforts',description='false 关掉，否则是档位表')
    智力:str|None=Field(None,alias='intelligence',description='智力档：低中高')
    价位:str|None=Field(None,alias='priceTier',description='价位档：低中高')
    兼容:兼容配置|None=Field(None,alias='compat',description='兼容开关')


class 模型目录项(模型配置):
    '带标识的目录条目'
    标识:str=Field(alias='id',min_length=1,description='模型标识')


class 路由配置(BaseModel):
    '一条提供方路由的配置。键名与上游 profile 一致'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    密钥环境:str|None=Field(None,alias='apiKeyEnv',description='保存密钥的环境变量或凭据名')
    展示名:str|None=Field(None,alias='displayName',description='界面上的展示名')
    协议:str|None=Field(None,alias='api',description='提供方协议')
    基址:str|None=Field(None,alias='baseURL',description='接口根地址')
    模型表:tuple[模型目录项,...]|None=Field(None,alias='models',description='模型目录')
    模型覆盖:dict[str,模型配置]|None=Field(None,alias='modelOverrides',description='按标识覆盖目录项')
    兼容:兼容配置|None=Field(None,alias='compat',description='兼容开关')
    默认上下文窗口:int=Field(默认上下文窗口,alias='defaultContextWindow',ge=1,description='默认上下文窗口')
    默认最大令牌:int=Field(默认最大输出,alias='defaultMaxTokens',ge=1,description='默认生成上限')
    默认输入:tuple[str,...]=Field(默认输入,alias='defaultInput',min_length=1,description='默认输入模态')
    请求头:dict[str,str]|None=Field(None,alias='headers',description='附加请求头')
    推理档位:str|None=Field(None,alias='reasoning',description='默认推理档位')
    思考预算:dict[str,float]|None=Field(None,alias='thinkingBudgets',description='各档位的思考预算')
    缓存保留:str|None=Field(None,alias='cacheRetention',description='缓存保留策略')
    传输:str|None=Field(None,alias='transport',description='传输方式')
    超时毫秒:int|None=Field(None,alias='timeoutMs',ge=0,description='一次请求的时限')
    连接超时毫秒:int|None=Field(None,alias='websocketConnectTimeoutMs',ge=0,description='建立连接的时限')
    空闲超时毫秒:float=Field(
        默认流空闲超时毫秒,alias='streamIdleTimeoutMs',gt=0,le=定时器延迟上限毫秒,
        description='流空闲多久算断')
    最大请求图字节:int=Field(
        默认最大请求图字节,alias='maxRequestImageBytes',ge=1,description='请求图片的字节上限')
    请求图像素预算:int=Field(
        默认请求图像素预算,alias='requestImagePixelBudget',ge=1,description='请求图片的像素预算')
    请求图最大字节:int=Field(
        默认请求图最大字节,alias='requestImageMaxBytes',ge=1,description='单张请求图片的字节上限')
    重试政策:object=Field(None,alias='retryPolicy',description='这条路由的重试政策')


class pi适配器配置(BaseModel):
    'pi-ai 适配器的插件配置：按路由键索引的提供方表'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    提供方表:dict[str,路由配置]=Field(
        default_factory=dict,alias='providers',description='提供方路由键到配置')

@数据类(frozen=True)
class 已解析路由:
    '一条已解析提供方路由：标量默认、目录诊断与派爱提供方'
    提供方:str
    展示名:str
    密钥引用:object=None
    推理档位:object=None
    头表:tuple|None=None
    思考预算:tuple|None=None
    缓存保留:object=None
    传输:object=None
    超时毫秒:object=None
    连接超时毫秒:object=None
    空闲超时毫秒:float=默认流空闲超时毫秒
    最大请求图字节:int=默认最大请求图字节
    请求图像素预算:int=默认请求图像素预算
    请求图最大字节:int=默认请求图最大字节
    重试政策:object=None
    配置上限:tuple=()
    模型错误:tuple=()
    档位表:tuple=()
    派爱提供方:object=None
    目录错误:object=None

    def 上限于(自身,模型:str)->object:
        '这条路由为某个模型显式写下的按次上限；目录继承的不算'
        for 标识,上限 in 自身.配置上限:
            if 标识==模型:
                return 上限
        return None

    def 错误于(自身,模型:str)->object:
        '这条路由为某个模型记下的诊断；没有则 None'
        for 标识,诊断 in 自身.模型错误:
            if 标识==模型:
                return 诊断
        return None

    def 档位于(自身,模型:str,键名:str)->object:
        '这条路由为某个模型声明的智力或价位档；没有则 None'
        for 标识,档位 in 自身.档位表:
            if 标识==模型:
                return 档位.get(键名)
        return None

@数据类(frozen=True)
class 路由表:
    '按提供方路由键索引的一代已解析路由'
    路由:tuple=()

    def 取(自身,提供方:str)->已解析路由|None:
        '按路由键取一条已解析路由；不拥有则 None'
        for 路由 in 自身.路由:
            if 路由.提供方==提供方:
                return 路由
        return None

    def 提供方列表(自身)->tuple:
        '表里全部路由键，按配置顺序'
        return tuple(路由.提供方 for 路由 in 自身.路由)

class 配置表解析工具:
    '提供方配置表的校验与解析：断言可服务、物化一代路由表、拒绝已删字段'
    @classmethod
    def 断言可服务(类,配置:object,先前:object=None):
        '拒绝新增或变更且无法服务的提供方配置。未变的已存配置不阻塞编辑另一提供方'
        提供方表=类._朴素表(配置)
        先前表=类._朴素表(先前) if 先前 is not None else {}
        变更={}
        for 提供方,配置项 in 提供方表.items():
            旧配置=先前表[提供方] if 提供方 in 先前表 else None
            if not json工具.json深度相等(配置项,旧配置):
                变更[提供方]=配置项
        类.解析配置表(变更)

    @staticmethod
    def _朴素表(配置:object)->dict:
        '模型或字典都收成 providers 那张表'
        if isinstance(配置,pi适配器配置):
            return 配置.model_dump(by_alias=True,exclude_none=True).get('providers',{})
        if isinstance(配置,dict):
            return 配置.get('providers',{}) or {}
        return {}

    @classmethod
    def 解析配置表(类,提供方表:object,校验:str='strict')->路由表:
        '解析标量默认并物化每路由可服务模型。校验为 strict 或 deferred'
        if isinstance(提供方表,pi适配器配置):
            提供方表=提供方表.model_dump(by_alias=True,exclude_none=True).get('providers',{})
        if isinstance(提供方表,list):
            raise 配置错误('llm-pi-ai: providers 现在是按提供方路由键控的字典，不是配置数组')
        #缺席当空表。空 dict 仍要迭代，不能用 or，否则和 JS 真值分叉
        if 提供方表 is None:
            条目列表=[]
        else:
            条目列表=list(提供方表.items())
        已校验=[]
        for 提供方,来源 in 条目列表:
            类.拒绝已删字段(提供方,来源)
            if len(提供方)==0:
                raise 配置错误('llm-pi-ai: 提供方名字不能为空')
            if 'baseURL' in 来源 and 来源['baseURL'] is not None and len(来源['baseURL'])==0:
                raise 配置错误(f'llm-pi-ai: 提供方 "{提供方}" 的 baseURL 是空的')
            if 'displayName' in 来源 and 来源['displayName'] is not None and len(来源['displayName'])==0:
                raise 配置错误(f'llm-pi-ai: 提供方 "{提供方}" 的展示名是空的')
            #显式写出的 0、空串或空列表不能被默认值吞掉，缺席才用默认
            if 'streamIdleTimeoutMs' in 来源 and 来源['streamIdleTimeoutMs'] is not None:
                空闲超时=来源['streamIdleTimeoutMs']
            else:
                空闲超时=默认流空闲超时毫秒
            if (not math.isfinite(空闲超时)) or 空闲超时<=0 or 空闲超时>定时器延迟上限毫秒:
                raise 配置错误(
                    f'llm-pi-ai: 提供方 "{提供方}" 的 streamIdleTimeoutMs 必须是不超过 {定时器延迟上限毫秒} 的正有限数',
                )
            if 'maxRequestImageBytes' in 来源 and 来源['maxRequestImageBytes'] is not None:
                最大请求图字节=来源['maxRequestImageBytes']
            else:
                最大请求图字节=默认最大请求图字节
            if (not isinstance(最大请求图字节,int) or isinstance(最大请求图字节,bool) or 最大请求图字节<=0):
                raise 配置错误(f'llm-pi-ai: 提供方 "{提供方}" 的 maxRequestImageBytes 必须是正整数')
            if 'requestImagePixelBudget' in 来源 and 来源['requestImagePixelBudget'] is not None:
                请求图像素预算=来源['requestImagePixelBudget']
            else:
                请求图像素预算=默认请求图像素预算
            if (not isinstance(请求图像素预算,int) or isinstance(请求图像素预算,bool) or 请求图像素预算<=0):
                raise 配置错误(f'llm-pi-ai: 提供方 "{提供方}" 的 requestImagePixelBudget 必须是正整数')
            if 'requestImageMaxBytes' in 来源 and 来源['requestImageMaxBytes'] is not None:
                请求图最大字节=来源['requestImageMaxBytes']
            else:
                请求图最大字节=默认请求图最大字节
            if (not isinstance(请求图最大字节,int) or isinstance(请求图最大字节,bool) or 请求图最大字节<=0):
                raise 配置错误(f'llm-pi-ai: 提供方 "{提供方}" 的 requestImageMaxBytes 必须是正整数')
            if 'defaultInput' in 来源 and 来源['defaultInput'] is not None:
                默认模态=list(来源['defaultInput'])
            else:
                默认模态=list(默认输入)
            if len(默认模态)==0:
                raise 配置错误(f'llm-pi-ai: 提供方 "{提供方}" 的 defaultInput 至少要有一种模态')
            if 'displayName' in 来源 and 来源['displayName'] is not None:
                展示名=来源['displayName']
            else:
                展示名=提供方
            if 'defaultContextWindow' in 来源 and 来源['defaultContextWindow'] is not None:
                默认窗口=来源['defaultContextWindow']
            else:
                默认窗口=默认上下文窗口
            if 'defaultMaxTokens' in 来源 and 来源['defaultMaxTokens'] is not None:
                默认上限=来源['defaultMaxTokens']
            else:
                默认上限=默认最大输出
            协议=来源['api'] if 'api' in 来源 and 来源['api'] is not None else None
            基址=来源['baseURL'] if 'baseURL' in 来源 and 来源['baseURL'] is not None else None
            模型列表=来源['models'] if 'models' in 来源 and 来源['models'] is not None else None
            覆盖=来源['modelOverrides'] if 'modelOverrides' in 来源 and 来源['modelOverrides'] is not None else None
            兼容=来源['compat'] if 'compat' in 来源 and 来源['compat'] is not None else None
            目录请求=目录路由请求(提供方,tuple(默认模态),默认窗口,默认上限,协议,基址,模型列表,覆盖,兼容)
            目录=None
            派爱提供方=None
            目录错误文=None
            #目录失败在延迟校验里收成诊断，严格模式继续抛
            try:
                目录=目录工具.解析路由模型(目录请求,校验)
                if len(目录.模型错误)>0:
                    目录错误文=目录.模型错误[0][1]
                点名凭证='apiKeyEnv' in 来源 and 来源['apiKeyEnv'] is not None
                规格=路由规格(提供方,展示名,目录.模型,点名凭证,协议,基址)
                派爱提供方=派提供方工具.构建(规格)
            except 目录错误 as 错误:
                if 校验=='strict':
                    raise 错误
                目录错误文=str(错误) if 目录错误文 is None else 目录错误文
            #标量默认与目录诊断是这条路由自己的事实，逐项写死，不再透传原始配置
            密钥引用=来源['apiKeyEnv'] if 'apiKeyEnv' in 来源 and 来源['apiKeyEnv'] is not None else None
            已校验.append(已解析路由(
                提供方=提供方,
                展示名=展示名,
                密钥引用=None if 密钥引用 is None else 凭证工具.凭证引用(密钥引用),
                推理档位=来源['reasoning'] if 'reasoning' in 来源 else None,
                头表=tuple((来源['headers']).items()) if 'headers' in 来源 and 来源['headers'] is not None else None,
                思考预算=tuple((来源['thinkingBudgets']).items()) if 'thinkingBudgets' in 来源 and 来源['thinkingBudgets'] is not None else None,
                缓存保留=来源['cacheRetention'] if 'cacheRetention' in 来源 else None,
                传输=来源['transport'] if 'transport' in 来源 else None,
                超时毫秒=来源['timeoutMs'] if 'timeoutMs' in 来源 else None,
                连接超时毫秒=来源['websocketConnectTimeoutMs'] if 'websocketConnectTimeoutMs' in 来源 else None,
                空闲超时毫秒=空闲超时,
                最大请求图字节=最大请求图字节,
                请求图像素预算=请求图像素预算,
                请求图最大字节=请求图最大字节,
                重试政策=llm.重试政策工具.解析重试政策(
                    来源['retryPolicy'] if 'retryPolicy' in 来源 else None,
                    'llm-pi-ai: provider "'+提供方+'" retryPolicy',
                ),
                配置上限=目录.配置上限 if 目录 is not None else (),
                模型错误=目录.模型错误 if 目录 is not None else (),
                档位表=目录.档位表 if 目录 is not None else (),
                派爱提供方=派爱提供方,
                目录错误=目录错误文,
            ))
        return 路由表(tuple(已校验))

    @staticmethod
    def 拒绝已删字段(提供方:str,来源:dict):
        '拒绝已删除的预发布配置字段并点名其替换。来源为单条路由 dict'
        if 'provider' in 来源:
            raise 配置错误(f'llm-pi-ai: 提供方 "{提供方}" 写了 provider，这个字段已经改到 providers 字典的键上')
        if 'maxRetries' in 来源 or 'maxRetryDelayMs' in 来源:
            raise 配置错误(
                f'llm-pi-ai: 提供方 "{提供方}" 写了 maxRetries 或 maxRetryDelayMs，这些字段已删除；恢复请交给 llm-retry',
            )
