'发现页的宿主入口。pluginMarket 服务由它自己的组合包提供'
lazy from . import (
    发现,
    市场,
    装配,
    异常,
    样式_插件详情区,
)
lazy from .发现 import (
    发现区,
    发现浏览,
    发现筛选,
    发现详情,
    发现对话框,
    呈现,
)
lazy from .市场 import (
    市场存储,
    插件详情区,
)
lazy from .发现.发现区 import 发现区 as 发现区类
lazy from .市场.市场存储 import 发现控制
lazy from .装配.应用 import 插件市场界面插件

__all__=['发现区','呈现','插件详情区','市场存储','样式_插件详情区','插件市场界面插件','异常']

default=插件市场界面插件
