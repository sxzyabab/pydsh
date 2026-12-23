'可选的 iframe 脚本环境提供方。有页面文档时登记；没有页面则空转'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from .iframe import 创建iframe工厂
from . import 异常

if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['脚本域iframe插件','注册iframe提供方']


def 注册iframe提供方(上下文:上下文,页面文档:object):
    '用这个提供方所在的页面文档登记 iframe 实现'
    上下文.scriptRealms.登记('iframe',创建iframe工厂({'document':页面文档}))


class 脚本域iframe插件:
    '有页面文档时登记；没有页面就只在宿主侧空转'
    依赖=['scriptRealms']#脚本域注册表由内核的 scriptRealms 插件提供

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        页面文档=配置值['document'] if 配置值 is not None and 'document' in 配置值 else None
        if 页面文档 is None:
            return#没有页面，无法建 iframe
        注册iframe提供方(上下文,页面文档)

default=脚本域iframe插件
