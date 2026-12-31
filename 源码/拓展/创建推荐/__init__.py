'把明确的界面需求做成可以单独安装的插件'
lazy from . import (
    类型,
    技能,
    生成组合包,
    创建推荐,
)
lazy from .创建推荐 import 创建推荐错误,创建推荐插件
lazy from .类型 import 页面字段

__all__=['创建推荐错误','创建推荐插件','页面字段']

default=创建推荐插件
