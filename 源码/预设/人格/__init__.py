"""一行可组装的人设，给单个智能体自己的系统提示词人设。
只在作用域里成立，用来遮蔽部署人设，否则预设换不掉身份。
"""
from __future__ import annotations
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.schemastery import 字符串字段,布尔字段
from ...内核.系统提示词 import 人设前缀段落名,人设后缀段落名
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['人格插件','人设前缀段落名','人设后缀段落名']

配置={
    'prefix':字符串字段(可空=False),#人设正文，必填
    'suffix':字符串字段(默认值=''),#后缀正文。省略即空，不继承部署后缀
    'complete':布尔字段(默认值=False),#让前缀独占整份系统提示词
    'includeRuntimeContext':布尔字段(默认值=True),
}

@数据类(frozen=True)
class 人格配置:
    '校验后的人设正文与开关'
    前缀:str
    后缀:str
    完整:bool
    含运行时上下文:bool

    @classmethod
    def 从原始(类,数据:dict|None)->人格配置:
        '从插件配置字典读出人设'
        if 数据 is None:
            数据={}
        前缀=数据['prefix'] if 'prefix' in 数据 else ''
        后缀=数据['suffix'] if 'suffix' in 数据 else ''
        完整=数据['complete'] if 'complete' in 数据 else False
        含运行时=数据['includeRuntimeContext'] if 'includeRuntimeContext' in 数据 else True
        return 类(前缀,后缀,完整 is True,含运行时 is not False)

class 人格插件:
    '为作用域登记人设。无作用域撞部署人设是刻意的。'
    依赖=['systemPrompt']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=人格配置.从原始(配置值)

    def 初始化(自身):
        '登记前缀与后缀段落，必要时抑制运行时上下文'
        上下文=自身.上下文
        配置值=自身.配置值
        前缀段落={
            'name':人设前缀段落名,
            'order':上下文.systemPrompt.获取段落顺序('DEPLOYMENT_PERSONA_PREFIX'),
            'text':配置值.前缀,
        }
        if 配置值.完整 is True:
            前缀段落['complete']=True

        def 挂前缀()->可调用:
            '登记人设前缀，拆除时撤回'
            return 上下文.systemPrompt.段落(前缀段落)

        def 挂后缀()->可调用:
            '登记人设后缀，拆除时撤回。空文本也遮蔽部署后缀，所以总是登记'
            return 上下文.systemPrompt.段落({
                'name':人设后缀段落名,
                'order':上下文.systemPrompt.获取段落顺序('DEPLOYMENT_PERSONA_SUFFIX'),
                'text':配置值.后缀,
            })

        上下文.副作用(挂前缀,'persona.section()')
        上下文.副作用(挂后缀,'persona.suffix()')
        if 配置值.含运行时上下文 is False:
            上下文.systemPrompt.抑制运行时上下文()

default=人格插件
