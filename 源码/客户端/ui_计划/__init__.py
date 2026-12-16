'计划插件。装配在 装配.py，界面组件在各自文件里'
from . import 计划
from . import 计划定义
from . import 审阅预览
from . import 计划元素
from . import 计划卡
from . import 计划预览
from . import 计划模式开关
from . import 样式_计划模式开关
from . import 样式_计划预览
from . import 装配
from . import 异常
from .装配 import 计划界面插件,插件标识

__all__=[
    '计划','计划定义','审阅预览','计划元素','计划卡','计划预览','计划模式开关',
    '样式_计划模式开关','样式_计划预览','装配','异常',
    '计划界面插件','插件标识',
]

default=计划界面插件
