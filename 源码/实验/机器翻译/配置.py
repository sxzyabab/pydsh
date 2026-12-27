'机器翻译的部署配置：默认路由、两个匿名端点与四处上限'
from __future__ import annotations
from typing import Literal
from urllib.parse import urlsplit as 拆网址,urlunsplit as 拼网址
from pydantic import BaseModel,ConfigDict,Field,field_validator
from ...工具.超时 import 定时器延迟上限毫秒

__all__=['翻译配置','默谷歌端点','默必应端点']

默谷歌端点='https://translate.googleapis.com/translate_a/single'
默必应端点='https://edge.microsoft.com/translate/translatetext'
端点消息='翻译端点必须是不带凭据、不带片段的 HTTP(S) 地址'


def 规范化端点(地址文本:str)->str:
    '只接受不带用户信息、不带片段的 http 或 https 地址；返回小写主机、补根路径的地址'
    拆开=拆网址(地址文本)
    if 拆开.scheme not in ('http','https') or not 拆开.hostname or 拆开.username or 拆开.password or 拆开.fragment!='':
        raise ValueError(端点消息)
    主机=拆开.hostname.lower()
    if ':' in 主机:
        主机='['+主机+']'
    if 拆开.port is not None:
        默认端口=(拆开.scheme=='http' and 拆开.port==80) or (拆开.scheme=='https' and 拆开.port==443)
        if not 默认端口:
            主机=主机+':'+str(拆开.port)
    路径=拆开.path if len(拆开.path)>0 else '/'
    return 拼网址((拆开.scheme,主机,路径,拆开.query,''))


class 翻译配置(BaseModel):
    '机器翻译的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    提供方:Literal['google','bing','deepseek-account','deepseek-official']=Field(
        'bing',alias='provider',description='请求没点名时用的路由')
    谷歌端点:str=Field(默谷歌端点,alias='googleEndpoint',description='谷歌匿名端点')
    必应端点:str=Field(默必应端点,alias='bingEndpoint',description='必应匿名端点')
    超时毫秒:int=Field(10000,alias='timeoutMs',gt=0,le=定时器延迟上限毫秒,description='匿名端点一次请求的上限')
    最大文本字符:int=Field(4000,alias='maxTextChars',ge=2,description='单次请求接受的 UTF-16 码元上限')
    最大响应字节:int=Field(1024*1024,alias='maxResponseBytes',gt=0,description='匿名端点应答的收集上限')
    深求超时毫秒:int=Field(60000,alias='deepseekTimeoutMs',gt=0,le=定时器延迟上限毫秒,description='付费路由一次请求的上限')
    深求最大输出令牌:int=Field(8192,alias='deepseekMaxOutputTokens',gt=0,description='付费路由单次生成的令牌上限')

    @field_validator('谷歌端点','必应端点')
    @classmethod
    def 核对端点(类,待验:str)->str:
        '端点不许带凭据和片段，否则会从地址里漏出账号'
        return 规范化端点(待验)

    def 匿名端点(自身,提供方:str)->str:
        '按匿名规格的提供方名选出端点'
        if 提供方=='google':
            return 自身.谷歌端点
        if 提供方=='bing':
            return 自身.必应端点
        raise ValueError('匿名翻译只接受谷歌或必应规格')
