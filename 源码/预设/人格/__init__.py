"""一行可组装的人设，给单个智能体自己的系统提示词人设。
只在作用域里成立，用来遮蔽部署人设，否则预设换不掉身份。
"""
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...内核.系统提示词 import 人设前缀段落名,人设后缀段落名
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['人格插件','人格配置','人设前缀段落名','人设后缀段落名']


class 人格配置(BaseModel):
    '人设正文与两个开关。prefix 必填，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    前缀:str=Field(alias='prefix',min_length=1,description='人设正文，必填')
    后缀:str=Field('',alias='suffix',description='后缀正文。省略即空，不继承部署后缀')
    完整:bool=Field(False,alias='complete',description='让前缀独占整份系统提示词')
    含运行时上下文:bool=Field(True,alias='includeRuntimeContext',description='是否附带运行时上下文')


class 人格插件:
    '为作用域登记人设。无作用域撞部署人设是刻意的。'
    依赖=['systemPrompt']
    Config=人格配置

    def __init__(自身,上下文:上下文,配置值:人格配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记前缀与后缀段落，必要时抑制运行时上下文'
        上下文=自身.上下文
        配置值=自身.配置值
        前缀顺序=上下文.systemPrompt.获取段落顺序('DEPLOYMENT_PERSONA_PREFIX')

        def 挂前缀()->可调用:
            '登记人设前缀，拆除时撤回'
            return 上下文.systemPrompt.段落(人设前缀段落名,前缀顺序,配置值.前缀,完整=配置值.完整)

        def 挂后缀()->可调用:
            '登记人设后缀，拆除时撤回。空文本也遮蔽部署后缀，所以总是登记'
            return 上下文.systemPrompt.段落(
                人设后缀段落名,
                上下文.systemPrompt.获取段落顺序('DEPLOYMENT_PERSONA_SUFFIX'),
                配置值.后缀,
            )

        上下文.副作用(挂前缀,'persona.section()')
        上下文.副作用(挂后缀,'persona.suffix()')
        if not 配置值.含运行时上下文:
            上下文.systemPrompt.抑制运行时上下文()

default=人格插件
