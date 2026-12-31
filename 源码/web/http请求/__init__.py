'向 web 注册匿名公开 HTTP(S) 抓取提供方'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy from ..web import 抓取上限
lazy from . import 异常,策略,提供方
lazy from .异常 import 抓取配置错误
lazy from .提供方 import HTTP抓取提供方
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['包名','网页抓取插件','抓取配置','抓取配置错误']

默认用户代理='deepseek-harness/0.0.1 (+https://github.com/deepseek-ai)'#产品代理，不是浏览器伪装

包名='@deepseek-ai/dsh-web-fetch-http'


class 抓取配置(BaseModel):
    '匿名 HTTP 抓取的上限。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    最大网址长度:int=Field(2048,alias='maxUrlLength',gt=0,description='接受的网址最大长度')
    最大响应字节数:int=Field(5000000,alias='maxResponseBytes',gt=0,description='响应正文的字节上限')
    最大正文字符数:int=Field(100000,alias='maxBodyChars',gt=0,description='交给模型的正文长度上限')
    超时毫秒:int=Field(30000,alias='timeoutMs',gt=0,le=定时器延迟上限毫秒,description='一次抓取的墙钟上限')
    最大重定向数:int=Field(5,alias='maxRedirects',ge=0,description='跟随重定向的上限，0 表示不跟随')
    用户代理:str=Field(默认用户代理,alias='userAgent',min_length=1,description='请求的 User-Agent')

    def 转上限(自身)->抓取上限:
        '收成 web 包认的上限对象'
        return 抓取上限(自身.最大网址长度,自身.最大响应字节数,自身.最大正文字符数,
            自身.超时毫秒,自身.最大重定向数,自身.用户代理)


class 网页抓取插件:
    '向 web 注册本地 HTTP(S) 抓取提供方'
    依赖=['web']
    Config=抓取配置

    def __init__(自身,上下文:上下文,配置值:抓取配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记抓取提供方'
        自身.上下文.web.注册抓取提供方(HTTP抓取提供方(自身.配置值.转上限()))


default=网页抓取插件
