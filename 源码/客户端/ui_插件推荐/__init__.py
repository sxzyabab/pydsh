'挂上插件推荐卡片'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from . import 挂载,卡片,解析,样式_卡片
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['挂载','卡片','解析','样式_卡片','插件推荐界面插件']


class 插件推荐界面插件:
    '挂上插件推荐卡片。返回卸除函数'
    依赖=['actionCards','pluginRecommendations','agents']
    可选依赖=['pluginNavigation']#详情入口要导航服务；缺了就只登记正文

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        return 挂载.挂载插件推荐(上下文)

default=插件推荐界面插件
