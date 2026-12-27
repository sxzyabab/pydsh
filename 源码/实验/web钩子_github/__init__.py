'面向 provider 中立 webhook 运行时的已签名 GitHub HTTP 适配器'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from pydantic import BaseModel,ConfigDict,Field,field_validator
if 仅类型检查:
    from ...依赖.cordis import 上下文
from ...凭据.凭据 import 凭证引用
from .事件分派 import 创建GitHub网络钩子事件分派
from . import (
    事件分派,
    正文,
    类型,
    异常,
)

包名='@deepseek-ai/dsh-webhook-github'


class github钩子配置(BaseModel):
    '已签名 GitHub 端点的路由与来源。四项都必填，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    source:str=Field(min_length=1,description='来源标识，去掉首尾空白后的非空字符串')
    path:str=Field(min_length=1,description='绝对路径，不能是根路径，不能带结尾斜杠、查询或片段')
    secretEnv:str=Field(min_length=1,description='保存签名密钥的凭据名')
    maxBodyBytes:int=Field(gt=0,description='请求正文的字节上限')

    @field_validator('source')
    @classmethod
    def 核对来源(类,待验:str)->str:
        '首尾空白会让人以为配的是另一个来源'
        if 待验.strip()!=待验:
            raise ValueError('source 不能带首尾空白')
        return 待验

    @field_validator('path')
    @classmethod
    def 核对路径(类,待验:str)->str:
        '路由按精确路径匹配，根路径与带查询的写法都登记不上'
        if not 待验.startswith('/') or 待验=='/' or 待验.endswith('/') or '?' in 待验 or '#' in 待验:
            raise ValueError('path 必须是绝对路径，不能是根路径，也不能带结尾斜杠、查询或片段')
        return 待验

__all__=['包名','web钩子_github插件','github钩子配置']
class web钩子_github插件:
    '在依赖的 WebServer 上登记一条已签名 GitHub 端点'
    依赖=['webServer','webhookRuntime','credentials']
    Config=github钩子配置

    def __init__(自身,上下文:上下文,配置值:github钩子配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        路由={
            'kind':'exact',
            'path':配置值.path,
            'handler':创建GitHub网络钩子事件分派(上下文,{
                'source':配置值.source,
                'secretEnv':凭证引用(配置值.secretEnv),
                'maxBodyBytes':配置值.maxBodyBytes,
            }),
        }
        def 挂路由():
            '登记精确路径'
            return 上下文.webServer.登记路由(路由)
        上下文.副作用(挂路由,f'webhook-github: {配置值.path}')

default=web钩子_github插件