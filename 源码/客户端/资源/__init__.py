'浏览器的资源模型。宿主插件体不向宿主树贡献任何东西'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import 资源,异常
lazy from .资源 import 资源地址存储
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['资源','异常','资源界面插件','资源地址存储']


class 资源界面插件:
    '提供 resources。消费方按地址取源，源上只有读快照与订两个方法'
    依赖=[]

    def __init__(自身,上下文:上下文,配置值:object=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        注册表=资源.资源注册表(上下文)#在应用顶层建造，供其它插件的应用阶段登记
        拆除服务=上下文.提供服务('resources',注册表)#服务面，返回值就是拆除器

        def 服务面寿命()->可调用:
            '服务面跟着插件一起卸。拆除器本身幂等，包一层只为带诊断名'
            return 拆除服务

        上下文.副作用(服务面寿命,'client-resources: service face')

default=资源界面插件
