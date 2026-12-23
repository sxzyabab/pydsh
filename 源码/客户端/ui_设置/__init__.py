from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.schemastery import 布尔字段,字典字段
from ...配置.配置 import 转成朴素配置,页面策略#组合入口转基线
from .开发者工具设置 import 开发者工具设置字段
from . import (
    配置表单,
    开发者工具,
    模式,
    配置表单类型,
    约定,
    异常,
    开发者工具设置,
)
from .配置表单 import 设置解析值变了,设置文档变了,设置命名空间变了
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '设置界面插件','配置','异常','开发者工具设置','配置表单',
    '开发者工具','模式','配置表单类型','约定',
    '设置解析值变了','设置文档变了','设置命名空间变了',
]

运行期启用=布尔字段(默认值=True)#易失副本，不改持久字段
运行期启用.meta={'volatile':True}#运行中可更新
配置={'enabled':运行期启用}#投影到浏览器的宿主偏好


class 设置界面插件:
    '登记 ui-settings 命名空间，建共享表单门面'
    依赖=[]#本包提供 configForms 与 settingsSchema，不能因为设置服务缺席而不激活
    Config=配置

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '建模式服务与表单门面，设置服务到位后登记本包的命名空间'
        上下文=自身.上下文
        配置值=自身.配置值
        模式.设置模式服务(上下文)
        入口={'enabled':True}
        if 配置值 is not None:
            入口=转成朴素配置(配置值)
        配置表单.配置表单集(上下文)

        def 接线(子上下文:上下文):
            '设置服务到位后登记本包的命名空间'
            子上下文.settings.登记命名空间(
                开发者工具设置.开发者工具命名空间,
                字典字段(字典结构=开发者工具设置字段),
                {'base':入口},
            )

            def 挂()->可调用:
                'auto 为 false，绑到本纤程'
                return 子上下文.settings.登记页面策略(页面策略(False),上下文.纤程)
            子上下文.副作用(挂)
        上下文.依赖启动(['settings'],接线)

default=设置界面插件
