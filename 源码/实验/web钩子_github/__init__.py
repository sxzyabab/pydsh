'面向 provider 中立 webhook 运行时的已签名 GitHub HTTP 适配器'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.schemastery import 字符串字段,整数字段
if 仅类型检查:
    from ...依赖.cordis import 上下文
from ...凭据.凭据 import 凭证引用
from .事件分派 import 创建GitHub网络钩子事件分派
from .异常 import GitHub网络钩子配置错误#路由与来源配置非法
from . import (
    事件分派,
    正文,
    类型,
    异常,
)

包名='@deepseek-ai/dsh-webhook-github'

配置={
    'source':字符串字段(),
    'path':字符串字段(),
    'secretEnv':字符串字段(),
    'maxBodyBytes':整数字段(),
}

__all__=['包名','web钩子_github插件','配置']

def 断言配置(配置值:dict):
    """校验 Schemastery 表达不了的路由与来源事实。
    配置为 dict
    """
    来源=配置值['source']
    if (not isinstance(来源,str)) or 来源.strip()!=来源 or 来源=='':
        raise GitHub网络钩子配置错误('webhook-github 的 source 必须是去掉首尾空白后的非空字符串')
    路径=配置值['path']
    if (not isinstance(路径,str)) or (not 路径.startswith('/')) or 路径=='/' or 路径.endswith('/') or '?' in 路径 or '#' in 路径:
        raise GitHub网络钩子配置错误('webhook-github 的 path 必须是绝对路径，不能是根路径，也不能带结尾斜杠、查询或片段')

class web钩子_github插件:
    '在依赖的 WebServer 上登记一条已签名 GitHub 端点'
    依赖=['webServer','webhookRuntime','credentials']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        断言配置(配置值)
        路由={
            'kind':'exact',
            'path':配置值['path'],
            'handler':创建GitHub网络钩子事件分派(上下文,{
                'source':配置值['source'],
                'secretEnv':凭证引用(配置值['secretEnv']),
                'maxBodyBytes':配置值['maxBodyBytes'],
            }),
        }
        def 挂路由():
            '登记精确路径'
            return 上下文.webServer.登记路由(路由)
        上下文.副作用(挂路由,f"webhook-github: {配置值['path']}")

default=web钩子_github插件