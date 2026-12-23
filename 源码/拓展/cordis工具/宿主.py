from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from .提供方 import 宿主巡检提供方
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['cordis工具宿主插件']

class cordis工具宿主插件:
    """按进程登记第一方宿主巡检提供方。
    注册表按 id 去重，本行挂在宿主组合里
    """
    依赖=['cordisInspect','tools']
    可选依赖=['pluginPackages']#包目录查得到就带上，查不到只回目录行

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        for 提供方 in 宿主巡检提供方(上下文):
            def 登记效果(当前:object=提供方)->object:
                '把该提供方挂进巡检注册表'
                return 上下文.cordisInspect.登记(当前)
            上下文.副作用(登记效果,'cordis-inspect-providers: '+提供方.清单['id'])

default=cordis工具宿主插件
