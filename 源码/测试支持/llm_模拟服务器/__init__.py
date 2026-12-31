'''模拟 LLM 服务器的包根：导入本包全部模块，再交出实现与插件类。

实现住在 服务器.py，命令行.py 与 入口.py 都从那里取符号；
若实现留在包根，包根导入它们会撞上「包根还没定义完」的真回边。
'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import 入口,命令行,服务器,异常
if 仅类型检查:
    from ...依赖.cordis import 上下文

lazy from .异常 import 模拟服务器错误
lazy from .服务器 import (
    模拟LLM行为名表,
    默认模拟LLM随机权重,
    模拟LLM定时器延迟上限毫秒,
    启动模拟LLM服务器,
)

__all__=[#仅中文公开名
    '模拟LLM行为名表','默认模拟LLM随机权重','模拟LLM定时器延迟上限毫秒',
    '启动模拟LLM服务器','模拟服务器插件',
]


class 模拟服务器插件:
    '模拟服务器由 harness 直接调用，无 Cordis 挂载面'
    依赖=[]

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '无挂载动作'

default=模拟服务器插件
