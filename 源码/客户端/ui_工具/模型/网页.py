'网页结果的读取。搜索的来源列与获取的状态码都从结果元数据来'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from urllib.parse import urlparse
lazy from .工具块 import 工具块读取

__all__=['网页来源','网页材料','网页解析']

搜索工具名='web_search'
获取工具名='web_fetch'
搜索形状='search'
获取形状='fetch'
安全协议=('http','https')


@数据类(frozen=True)
class 网页来源:
    '一条搜索来源。标题、摘要与日期缺席为 None'
    网址:str
    标题:str|None=None
    摘要:str|None=None
    日期:str|None=None


@数据类(frozen=True)
class 网页材料:
    '一张网页结果的只读材料。搜索用来源列与答案，获取用网址与状态码'
    种类:str
    网址:str=''
    状态码:int|None=None
    答案:str=''
    来源列:tuple=()
    截断:bool=False

    def 计算份额(自身)->dict:
        '交给 网页块 的份额。键名是内容块的组件协议原文'
        份额={'kind':自身.种类,'truncated':自身.截断}
        if 自身.种类==获取形状:
            份额['url']=自身.网址
            份额['statusCode']=自身.状态码
            return 份额
        来源列=[]
        for 来源 in 自身.来源列:
            条目={'url':来源.网址}
            if 来源.标题 is not None:
                条目['title']=来源.标题
            if 来源.摘要 is not None:
                条目['snippet']=来源.摘要
            if 来源.日期 is not None:
                条目['publishedAt']=来源.日期
            来源列.append(条目)
        份额['sources']=来源列
        if 自身.答案!='':
            份额['answer']=自身.答案
        return 份额


class 网页解析:
    '网页搜索与获取的调用与结果读法'

    @staticmethod
    def 读来源列(值:object)->tuple|None:
        '每条至少有 url。其余三项可选，出现时必须是字符串'
        if type(值) is not list:
            return None
        来源列=[]
        for 来源 in 值:
            if type(来源) is not dict:
                return None
            网址=来源.get('url')
            if type(网址) is not str:
                return None
            标题=来源.get('title')
            摘要=来源.get('snippet')
            日期=来源.get('publishedAt')
            for 键,值项 in (('title',标题),('snippet',摘要),('publishedAt',日期)):
                if 键 in 来源 and type(值项) is not str:
                    return None
            来源列.append(网页来源(网址=网址,标题=标题,摘要=摘要,日期=日期))
        return tuple(来源列)

    @classmethod
    def 是网页调用(类,块:dict)->str|None:
        '搜索的 queries 或获取的 url，返回工具名'
        已解析=工具块读取.解析调用(块)
        if 已解析 is None:
            return None
        if 已解析.名称==搜索工具名:
            查询=已解析.参数.get('queries')
            if type(查询) is not list or len(查询)==0:
                return None
            for 项 in 查询:
                if type(项) is not str or 项.strip()=='':
                    return None
            return 搜索工具名
        if 已解析.名称==获取工具名:
            网址=已解析.参数.get('url')
            if type(网址) is str and 网址.strip()!='':
                return 获取工具名
        return None

    @classmethod
    def 解析网页材料(类,块:dict)->网页材料|None:
        '已结算的根网页材料。非网页工具、失败或元数据不合法时给 None'
        if 块.get('parentCallId') is not None or 'kind' not in 块 or 块.get('isError'):
            return None
        工具=类.是网页调用(块)
        元数据=块.get('meta')
        if 工具 is None or type(元数据) is not dict:
            return None
        截断=元数据.get('truncated')
        if type(截断) is not bool:
            return None
        if 工具==搜索工具名:
            来源列=类.读来源列(元数据.get('sources'))
            if 来源列 is None:
                return None
            答案=元数据.get('answer')
            if 'answer' in 元数据 and type(答案) is not str:
                return None
            return 网页材料(
                种类=搜索形状,来源列=来源列,答案=答案 if 答案 is not None else '',截断=截断)
        网址=元数据.get('url')
        状态码=元数据.get('statusCode')
        if type(网址) is not str or type(状态码) is not int:
            return None
        return 网页材料(种类=获取形状,网址=网址,状态码=状态码,截断=截断)

    @staticmethod
    def 网页获取链接(块:dict)->str|None:
        '获取参数里的 http 或 https。其他协议或认不出则没有'
        已解析=工具块读取.解析调用(块)
        if 已解析 is None or 已解析.名称!=获取工具名:
            return None
        网址=已解析.参数.get('url')
        if type(网址) is not str:
            return None
        try:
            解析=urlparse(网址)
        except ValueError:
            return None
        return 网址 if 解析.scheme in 安全协议 else None
