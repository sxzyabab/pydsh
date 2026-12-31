'''本包术语：
网络插件：每个上下文一份的 web 访问服务。搜索和抓取各有一张提供方表。
解析提供方：执行时才选定。已配置的 id 优先；没配置时必须恰好有一个可用提供方。
谁注册提供方，谁在纤程拆除时摘掉。
'''
from __future__ import annotations
lazy import os
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...依赖.cordis import 服务
lazy from . import 异常
lazy from .异常 import (
    网络错误,网址非法,网址被拒绝,内容类型不支持,响应过大,抓取超时,重定向被拒,
    提供方失败,缺少凭据,配置提供方缺失,配置提供方不可用,没有提供方,提供方歧义,提供方重复,
    取失败码,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '包名','网络插件','网络配置','网络错误','取失败码',
    '网址非法','网址被拒绝','内容类型不支持','响应过大','抓取超时','重定向被拒',
    '提供方失败','缺少凭据','配置提供方缺失','配置提供方不可用','没有提供方','提供方歧义','提供方重复',
    '搜索提供方环境键','抓取提供方环境键','网络运行时配置字段',
    '搜索请求','搜索来源','搜索结果','抓取请求','抓取正文','抓取结果','抓取上限',
]

搜索提供方环境键='DSH_WEB_SEARCH_PROVIDER'
抓取提供方环境键='DSH_WEB_FETCH_PROVIDER'
网络运行时配置字段=('searchProvider','fetchProvider')
包名='@deepseek-ai/dsh-web'


@数据类(frozen=True)
class 搜索请求:
    '一次搜索交给提供方的查询与条数上限'
    查询:str
    最大结果数:int|None=None


@数据类(frozen=True)
class 搜索来源:
    '一条搜索命中。缺席的展示字段不进字典'
    网址:str
    标题:str|None=None
    摘要:str|None=None
    发布于:str|None=None
    总结:str|None=None

    def 转字典(自身)->dict:
        '写成工具结果里的一条来源'
        结果={'url':自身.网址}
        if 自身.标题 is not None:
            结果['title']=自身.标题
        if 自身.摘要 is not None:
            结果['snippet']=自身.摘要
        if 自身.发布于 is not None:
            结果['publishedAt']=自身.发布于
        if 自身.总结 is not None:
            结果['summary']=自身.总结
        return 结果


@数据类(frozen=True)
class 搜索结果:
    '一次搜索的来源列表。内容缺席时不进字典'
    来源:tuple
    已截断:bool
    内容:str|None=None

    def 转字典(自身)->dict:
        '写成工具结果'
        结果={
            'sources':[一条.转字典() for 一条 in 自身.来源],
            'truncated':自身.已截断,
        }
        if 自身.内容 is not None:
            结果['content']=自身.内容
        return 结果


@数据类(frozen=True)
class 抓取正文:
    '按内容类型分过类的正文'
    种类:str
    内容:str

    def 转字典(自身)->dict:
        '写成工具结果里的 body'
        return {'kind':自身.种类,'content':自身.内容}


@数据类(frozen=True)
class 抓取请求:
    '一次抓取要取的网址'
    网址:str


@数据类(frozen=True)
class 抓取结果:
    '一次抓取的最终网址、状态、正文与是否截断'
    网址:str
    状态码:int
    正文:抓取正文
    已截断:bool

    def 转字典(自身)->dict:
        '写成工具结果'
        return {
            'url':自身.网址,
            'statusCode':自身.状态码,
            'body':自身.正文.转字典(),
            'truncated':自身.已截断,
        }


@数据类(frozen=True)
class 抓取上限:
    '匿名 HTTP 抓取已经校验过的上限'
    最大网址长度:int
    最大响应字节数:int
    最大正文字符数:int
    超时毫秒:int
    最大重定向数:int
    用户代理:str


@数据类
class 提供方选择:
    '一次解析用的注册表，以及可选的配置 id。没配置时配置标识为空'
    注册表:dict
    配置标识:object=None


class 提供方解析工具:
    '按配置标识或唯一可用提供方选定一次执行要用的提供方'
    @staticmethod
    def 解析提供方(选择:提供方选择)->object:
        """解析出选定提供方，或抛出对应的网络错误。
        选择从不依赖注册顺序"""
        配置标识=选择.配置标识
        注册表=选择.注册表
        if 配置标识 is not None:
            提供方=注册表[配置标识] if 配置标识 in 注册表 else None
            if 提供方 is None:
                raise 配置提供方缺失(f'配置的网页提供方 {配置标识!r} 没有登记')
            if 提供方.可用() is not True:
                raise 配置提供方不可用(f'配置的网页提供方 {配置标识!r} 已登记但当前不可用')
            return 提供方
        可用列表=[]
        for 提供方 in 注册表.values():
            if 提供方.可用() is True:
                可用列表.append(提供方)
        if len(可用列表)==0:
            raise 没有提供方('没有登记任何可用的网页提供方')
        if len(可用列表)>1:
            标识拼接=', '.join([str(方.标识) for 方 in 可用列表])
            raise 提供方歧义(f'登记了多个可用的网页提供方（{标识拼接}）；请显式配置一个')
        return 可用列表[0]


def 截断来源(结果:搜索结果,上限:int|None)->搜索结果:
    '对搜索结果强制最大结果数：截断来源并打标记'
    if 上限 is None or len(结果.来源)<=上限:
        return 结果
    return 搜索结果(结果.来源[:上限],True,结果.内容)


class 网络配置(BaseModel):
    '部署选定的搜索与抓取提供方。缺席表示按唯一可用提供方自动选'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    搜索提供方:str|None=Field(None,alias='searchProvider',description='搜索提供方标识，省略则用唯一可用者')
    抓取提供方:str|None=Field(None,alias='fetchProvider',description='抓取提供方标识，省略则用唯一可用者')


class 网络插件(服务):
    '每个上下文一份。执行时按配置 id 或唯一可用提供方选定'
    Config=网络配置

    def __init__(自身,上下文:上下文,配置:网络配置):
        """以 web 名注册服务。
        环境变量 DSH_WEB_*_PROVIDER 与配置字段等价，不是隐藏优先级链"""
        super().__init__(上下文,'web')
        搜索标识=配置.搜索提供方
        if 搜索标识 is None and 搜索提供方环境键 in os.environ:
            搜索标识=os.environ[搜索提供方环境键]
        抓取标识=配置.抓取提供方
        if 抓取标识 is None and 抓取提供方环境键 in os.environ:
            抓取标识=os.environ[抓取提供方环境键]
        自身.搜索提供方标识=搜索标识
        自身.抓取提供方标识=抓取标识
        自身.搜索提供方表={}
        自身.抓取提供方表={}

    def 注册搜索提供方(自身,提供方:object)->可调用:
        """注册搜索提供方。
        标识已占用则抛提供方重复。
        返回拆除器。拆除失败向上抛"""
        return 自身.注册提供方(自身.搜索提供方表,提供方)

    def 注册抓取提供方(自身,提供方:object)->可调用:
        """注册抓取提供方。
        标识已占用则抛提供方重复。
        返回拆除器。拆除失败向上抛"""
        return 自身.注册提供方(自身.抓取提供方表,提供方)

    def 注册提供方(自身,提供方表:dict,提供方:object)->可调用:
        """写入一张提供方注册表。
        标识已占用则拒绝；纤程销毁时注销"""
        标识=提供方.标识
        if 标识 in 提供方表:
            raise 提供方重复(f'标识为 {标识!r} 的网页提供方已经登记过了')
        def 挂上()->可调用:
            '写入注册表并在拆除时删除'
            提供方表[标识]=提供方
            def 摘掉():
                '销毁时从注册表删除'
                提供方表.pop(标识,None)
            return 摘掉
        释放=自身.ctx.副作用(挂上,'web.registerProvider()')
        def 同步拆除():
            '丢掉副作用返回值的同步拆除。失败向上抛'
            释放()
        return 同步拆除

    def 搜索(自身,请求:搜索请求)->搜索结果:
        '经选定提供方跑一次搜索；超过最大结果数则截断来源并标记已截断'
        提供方=提供方解析工具.解析提供方(提供方选择(自身.搜索提供方表,自身.搜索提供方标识))
        结果=提供方.搜索(请求)
        return 截断来源(结果,请求.最大结果数)

    def 抓取(自身,请求:抓取请求)->抓取结果:
        """经选定提供方检索一个 URL。
        非 2xx 响应是结果，不是抛错"""
        提供方=提供方解析工具.解析提供方(提供方选择(自身.抓取提供方表,自身.抓取提供方标识))
        return 提供方.抓取(请求)


default=网络插件
