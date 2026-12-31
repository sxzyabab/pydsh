'浏览器一半：官方构建才把侧栏标志和名称登记进槽位'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os
lazy from .品牌 import 官方品牌标志,官方品牌名称#两个槽位要画的描述
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['品牌官方界面插件']

构建环境=os.environ#DSH_CLIENT_BUILD_PROFILE 由官方构建写入


class 品牌官方界面插件:
    '官方构建才登记侧栏标志和名称。对话主视觉的鱼不在这里'
    依赖=['slots']#槽位登记表

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        if 构建环境.get('DSH_CLIENT_BUILD_PROFILE')!='official':
            return#非官方构建不登记

        def 侧栏标志(份额:dict)->官方品牌标志:
            '侧栏把边长放在拥有方键 size'
            return 官方品牌标志(份额['size'])

        def 侧栏名称(份额:dict)->官方品牌名称:
            '名称槽的拥有方份额是空的，不读里面的键'
            return 官方品牌名称()

        def 登记标志和名称():
            '两个槽一起登记，卸下时按相反顺序拆'
            yield 上下文.slots.register({'name':'sidebar.brand.mark'},侧栏标志)
            yield 上下文.slots.register({'name':'sidebar.brand.name'},侧栏名称)

        def 等名称槽()->object:
            '标志槽已经声明。再等名称槽，然后把这一组登记进去'
            return 上下文.slots.inject('sidebar.brand.name',登记标志和名称)

        上下文.slots.inject('sidebar.brand.mark',等名称槽)#等标志槽声明

default=品牌官方界面插件
