'智能体循环设置的表单暂存。模型是共享数据，读取与动作由共享函数完成'
from __future__ import annotations
lazy from dataclasses import dataclass
lazy from ..ui_基础界面组件 import (
    设置表单模型,字段规格,
)

__all__=['智能体循环命名空间','智能体循环表单','智能体循环表单工具','设置表单变了']

智能体循环命名空间='agent-loop'
设置表单变了='ui-settings-form/changed'#共享设置表单模型.变了 广播，暂存与重读都叫它


@dataclass
class 智能体循环表单:
    '一个命名空间的暂存。字段都是共享模型的'
    模型:设置表单模型

    def 读(自身)->dict:
        '这一轮的设置快照'
        return 智能体循环表单工具.读表单(自身)

    @classmethod
    def 新建(类,作用域:object)->智能体循环表单:
        '绑定命名空间，暂存与重读订阅跟着模型走'
        模型=设置表单模型.新建(作用域.上下文,作用域,[字段规格.数字字段('maxParallelToolCalls')])
        return 类(模型=模型)


class 智能体循环表单工具:
    '智能体循环设置表单的读取与槽位注入'

    @staticmethod
    def 读表单(表单:智能体循环表单)->dict:
        '这一轮要显示的字段视图。渲染期算一次，不缓存'
        模型=表单.模型
        return {
            **模型.外壳(),
            'maxParallelToolCalls':模型.字段('maxParallelToolCalls'),
        }

    @staticmethod
    def 注入(表单:智能体循环表单)->dict:
        '槽位登记用的表单对象，以及四个表单动作'
        return {'表单':表单,**表单.模型.动作()}
