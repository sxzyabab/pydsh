'''给需要与用户同步进展的智能体提供进度提示。

在挂载作用域登记一个系统提示词段落；卸载条目即移除该登记。'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['进度更新插件','进度更新指引']

进度更新指引=(
    '开始动手之前，以及到自然的检查点时，给用户发一两句进展说明，'
    '好让他们跟得上。说清你刚发现了什么或刚做完了什么，以及接下来要做什么。'
)


class 进度更新插件:
    '在挂载作用域登记 behavior:progress-updates 段落'
    依赖=['systemPrompt']

    def __init__(自身,上下文:上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        '登记段落。登记归本插件上下文所有，卸载即移除'
        上下文=自身.上下文

        def 挂段落(提示上下文:上下文,*位置参数:object):
            提示上下文.systemPrompt.段落(
                'behavior:progress-updates',
                提示上下文.systemPrompt.获取段落顺序('BEHAVIOR_PROGRESS_UPDATES'),
                进度更新指引,
            )
        上下文.依赖启动(['systemPrompt'],挂段落)


default=进度更新插件
