'声明面入口。分享宿主等中继之前，插件就要能登记端点'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .宿主.查看者.查看者声明 import 查看者声明
if 仅类型检查:
    from ...依赖.cordis import 上下文
__all__=['查看者声明入口插件']

class 查看者声明入口插件:
    '服务跟这条入口的纤程一样长'
    依赖=[]

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        查看者声明(上下文)

default=查看者声明入口插件
