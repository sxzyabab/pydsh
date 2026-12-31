'查看页上的会话插件。这一页的查看状态由它持有'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .查看者状态 import 查看者页面存储
if 仅类型检查:
    from ....依赖.cordis import 上下文
__all__=['查看者会话插件']

class 查看者会话插件:
    '提供这一页唯一的查看状态。其它查看页插件从这里读'
    依赖=[]

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        上下文.反射.提供服务('liveshareViewerPage',查看者页面存储(上下文))

default=查看者会话插件
