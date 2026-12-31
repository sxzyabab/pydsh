'官方插件推荐卡片'
lazy from . import (
    类型,
    技能,
    插件推荐,
)
lazy from .插件推荐 import 插件推荐入口插件
lazy from .类型 import 插件名

__all__=['插件推荐入口插件','插件名']

default=插件推荐入口插件
