'DeepSeek OpenAI 兼容线路的连接事实与显式解析。接口形态取自官方文档：base_url 为 https://api.deepseek.com，对话走 /chat/completions'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from typing import TYPE_CHECKING as 仅类型检查
from urllib.parse import urlparse as 解析网址
from ...依赖.schemastery import (
    字符串字段,
    整数字段,
    数字字段,
    列表字段,
    枚举字段,
    常量字段,
)
from ...凭据.凭据 import 凭证引用
from ...工具.超时 import 定时器延迟上限毫秒
from ..llm import 重试政策工具
from .异常 import 深求开放线路错误
if 仅类型检查:
    from ...工具.启动环境 import 启动环境快照

__all__=(
    '配置','默认基址','默认接口密钥环境','基址环境','默认模型列表','连接事实解析器',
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

目录模型={
    'id':字符串字段(可空=False),
    'name':字符串字段(),
    'description':字符串字段(),
    'contextWindow':整数字段(最小=1),
    'maxTokens':整数字段(最小=1),
    'inputModalities':列表字段(枚举字段(常量字段('text')),默认值=['text']),
}

配置={
    'apiKeyEnv':字符串字段(),
    'baseURL':字符串字段(),
    'thinking':枚举字段(常量字段('enabled'),常量字段('disabled')),
    'reasoningEffort':枚举字段(常量字段('off'),常量字段('low'),常量字段('high'),常量字段('max')),
    'maxTokens':整数字段(最小=1),
    'defaultContextWindow':整数字段(最小=1),
    'models':列表字段(目录模型),
    'streamIdleTimeoutMs':数字字段(最小=1,最大=定时器延迟上限毫秒),
    'retryPolicy':'重试政策模式',
}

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
    '原始配置到已校验连接事实的逐项校验与补全'
    @staticmethod
    def 解析模型目录(模型列表:list|None,默认上下文窗口值:int)->tuple:
        '校验并补全模型目录；id 必须唯一且非空'
        if 模型列表 is None or len(模型列表)==0:
            模型列表=默认模型列表
        见过的标识=set()
        条目列表=[]
        for 模型 in 模型列表:
            标识=模型['id']
            if not isinstance(标识,str) or len(标识)==0:
                raise 深求开放线路错误('llm-deepseek-openai: 目录模型的 id 必须是非空字符串')
            if 标识 in 见过的标识:
                raise 深求开放线路错误('llm-deepseek-openai: 重复的目录模型 "'+标识+'"')
            见过的标识.add(标识)
            名称=模型['name'] if 'name' in 模型 and 模型['name'] is not None else 标识
            描述=模型['description'] if 'description' in 模型 and 模型['description'] is not None else None
            窗口=模型['contextWindow'] if 'contextWindow' in 模型 and 模型['contextWindow'] is not None else 默认上下文窗口值
            上限=模型['maxTokens'] if 'maxTokens' in 模型 and 模型['maxTokens'] is not None else None
            模态=tuple(模型['inputModalities']) if 'inputModalities' in 模型 and 模型['inputModalities'] is not None else ('text',)
            条目列表.append(目录模型条目(标识,名称,描述,窗口,上限,模态))
        return tuple(条目列表)

    @staticmethod
    def 正整数(原始配置:dict,键:str,默认值:int)->int:
        '取正整数配置项'
        配置值=原始配置[键] if 键 in 原始配置 else 默认值
        if isinstance(配置值,bool) or not isinstance(配置值,int) or 配置值<=0:
            raise 深求开放线路错误('llm-deepseek-openai: '+键+' 必须是正整数')
        return 配置值

    @staticmethod
    def 正数(原始配置:dict,键:str,默认值:int|float)->int|float:
        '取不超过定时器上限的正数配置项'
        配置值=原始配置[键] if 键 in 原始配置 else 默认值
        if (not isinstance(配置值,(int,float))) or isinstance(配置值,bool) or 配置值<=0 or 配置值>定时器延迟上限毫秒:
            raise 深求开放线路错误('llm-deepseek-openai: '+键+' 必须是不超过 '+str(定时器延迟上限毫秒)+' 的正数')
        return 配置值

    @staticmethod
    def 基址(原始配置:dict,环境:启动环境快照|None)->str:
        '基址优先取配置，否则读 DEEPSEEK_BASE_URL，且不能带凭证、查询或片段'
        if 'baseURL' in 原始配置 and 原始配置['baseURL'] is not None and 原始配置['baseURL']!='':
            基址=原始配置['baseURL']
        else:
            环境项=环境[基址环境] if 环境 is not None else None
            基址=环境项['value'] if 环境项 is not None and 环境项['value'] else 默认基址
        解析=解析网址(基址)
        if 解析.scheme not in ('http','https') or 解析.username or 解析.password or 解析.query or 解析.fragment:
            raise 深求开放线路错误('llm-deepseek-openai: baseURL 必须是不带凭证、查询与片段的 HTTP(S) 根')
        return 基址

    @classmethod
    def 解析(类,原始配置:dict,环境:启动环境快照|None=None)->开放连接:
        '从原始配置到已校验连接事实的那一次显式解析步骤'
        #关闭思考时，推理力度只能是 off
        思考=原始配置['thinking'] if 'thinking' in 原始配置 else None
        力度=原始配置['reasoningEffort'] if 'reasoningEffort' in 原始配置 else None
        if 思考=='disabled' and 力度 is not None and 力度!='off':
            raise 深求开放线路错误('llm-deepseek-openai: thinking 关闭时 reasoningEffort 只能是 off')
        #窗口、输出上限与流空闲超时都必须落在允许范围内
        上下文窗口=类.正整数(原始配置,'defaultContextWindow',默认上下文窗口)
        上限=类.正整数(原始配置,'maxTokens',默认最大令牌)
        空闲超时=类.正数(原始配置,'streamIdleTimeoutMs',默认流空闲超时毫秒)
        密钥环境=原始配置['apiKeyEnv'] if 'apiKeyEnv' in 原始配置 and 原始配置['apiKeyEnv'] is not None else 默认接口密钥环境
        模型目录=类.解析模型目录(原始配置['models'] if 'models' in 原始配置 else None,上下文窗口)
        政策=重试政策工具.解析重试政策(原始配置['retryPolicy'] if 'retryPolicy' in 原始配置 else None,'llm-deepseek-openai: retryPolicy')
        return 开放连接(
            凭证引用(密钥环境),
            类.基址(原始配置,环境),
            思考设置(思考,力度),
            上限,
            模型目录,
            空闲超时,
            政策,
        )

    @staticmethod
    def 朴素选项(配置值:dict)->dict:
        '读出已校验配置后面的当前值'
        结果={}
        for 字段名,字段值 in 配置值.items():
            if hasattr(字段值,'get') and callable(字段值.get):
                结果[字段名]=字段值.get()
            else:
                结果[字段名]=字段值
        return 结果
