'浏览器里的审批：固定快捷键，并消费作用域里的审批瀑布'
from . import 审批面板
from . import 约定
from . import 样式_审批面板
from . import 装配
from . import 异常
from .装配 import 审批界面插件

__all__=[
    '审批面板','约定','样式_审批面板','装配','异常',
    '审批界面插件',
]

default=审批界面插件
