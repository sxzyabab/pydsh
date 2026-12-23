'向 web 注册 DeepSeek Search 与 Fetch API 提供方'
from __future__ import annotations
import types
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.schemastery import 字符串字段,整数字段,布尔字段
from .传输 import 凭据就绪,深度求索网页认证
from .搜索 import (
    搜索接口提供方标识,
    网页接口基址,
    默认条数,
    深度求索搜索接口提供方,
    映射搜索响应,
)
from .抓取 import 抓取接口提供方标识,深度求索抓取接口提供方
from . import 传输,搜索,抓取
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..web import 搜索请求,抓取请求,搜索结果,抓取结果

__all__=[
    'web_deepseek_api插件','配置',
    '搜索接口提供方标识','抓取接口提供方标识','网页接口基址','默认条数',
    '深度求索搜索接口提供方','深度求索抓取接口提供方','映射搜索响应',
    '传输','搜索','抓取',
]


def 读取易失(字段:object)->object:
    '易失单元格读 get。普通值原样返回'
    if isinstance(字段,(dict,list,str,bytes,bytearray,bool,int,float)) or 字段 is None:
        return 字段
    取值=getattr(字段,'get',None)
    if callable(取值):
        return 取值()
    return 字段


def 易失(字段:object,角色:str|None=None)->object:
    '标记运行中可更新。角色是设置面的 secret 或 credential-ref'
    元={'volatile':True}
    if 角色 is not None:
        元['role']=角色
    字段.meta=元
    return 字段


配置={
    'apiKey':易失(字符串字段(),'secret'),
    'apiKeyEnv':易失(字符串字段(默认值='DEEPSEEK_API_KEY'),'credential-ref'),
    'baseURL':易失(字符串字段(默认值=网页接口基址)),
    'count':易失(整数字段(最小=1,最大=50,默认值=默认条数)),
    'sendOriginalQuestion':易失(布尔字段(默认值=True)),
}


def 最近用户问题(会话:object)->str|None:
    '当前轮次触发搜索的那条用户提示。别的 user 来源不算'
    if 会话 is None:
        return None
    命中=None
    for 消息 in 会话.派生消息():
        来源=消息.get('source') if isinstance(消息,dict) else None
        if isinstance(消息,dict) and 消息.get('role')=='user' and isinstance(来源,dict) and 来源.get('kind')=='user':
            命中=消息
    if 命中 is None:
        return None
    块列表=命中.get('content')
    if not isinstance(块列表,list):
        return None
    文本=[]
    for 块 in 块列表:
        if isinstance(块,dict) and 块.get('type')=='text' and isinstance(块.get('text'),str):
            文本.append(块['text'])
    return '\n'.join(文本)


class web_deepseek_api插件:
    '注册两个提供方。每次操作重读这一份易失设置'
    依赖=['web']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        #每次操作通过这些闭包重读易失密钥、地址和条数
        def 密钥配置()->dict:
            '这一次的密钥和引用'
            return {
                'apiKey':读取易失(配置值['apiKey']) if 'apiKey' in 配置值 else None,
                'apiKeyEnv':读取易失(配置值['apiKeyEnv']),
            }

        def 认证()->dict:
            '这一次的认证来源'
            return 深度求索网页认证(上下文,密钥配置())

        def 就绪(路由:object)->bool:
            '这一路由是否有可发送的凭据'
            当前=密钥配置()
            当前['baseURL']=读取易失(配置值['baseURL'])
            return 凭据就绪(上下文,当前,路由)

        def 搜索选项()->dict:
            '这一次搜索的选项'
            选项=认证()
            选项['baseURL']=读取易失(配置值['baseURL'])
            选项['count']=读取易失(配置值['count'])
            if 读取易失(配置值['sendOriginalQuestion']) is True:
                def 原问题()->str|None:
                    '发起会话里最近一条用户提示'
                    智能体=上下文.获取服务('agents')
                    发起方=None if 智能体 is None else 智能体.当前发起方()
                    会话=None if 发起方 is None else 发起方.session
                    return 最近用户问题(会话)
                选项['originalQuestion']=原问题
            return 选项

        def 抓取选项()->dict:
            '这一次抓取的选项'
            选项=认证()
            选项['baseURL']=读取易失(配置值['baseURL'])
            return 选项

        搜索接口=深度求索搜索接口提供方(搜索选项)
        抓取接口=深度求索抓取接口提供方(抓取选项)

        #登记的是薄包装，可用和执行都走到这一次的选项
        def 搜索可用()->bool:
            '搜索提供方当前是否可注册使用'
            return 搜索接口.可用()

        def 搜索一次(请求:搜索请求)->搜索结果:
            '跑一次搜索'
            return 搜索接口.搜索(请求)

        def 抓取可用()->bool:
            '抓取提供方当前是否可注册使用'
            return 抓取接口.可用()

        def 抓取一次(请求:抓取请求)->抓取结果:
            '跑一次抓取'
            return 抓取接口.抓取(请求)

        登记=types.SimpleNamespace
        上下文.web.注册搜索提供方(登记(
            标识=搜索接口.标识,
            可用=搜索可用,
            ready=就绪,
            搜索=搜索一次,
        ))
        上下文.web.注册抓取提供方(登记(
            标识=抓取接口.标识,
            可用=抓取可用,
            ready=就绪,
            抓取=抓取一次,
        ))

default=web_deepseek_api插件
