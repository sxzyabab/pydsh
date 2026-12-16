'智能体循环设置的表单暂存。模型是共享数据，读取与动作由共享函数完成'
from dataclasses import dataclass
from ..ui_基础界面组件 import (
    设置表单模型,外壳,字段,动作,设置数字字段,
)

__all__=['智能体循环命名空间','智能体循环表单','读表单','设置表单变了','注入']

智能体循环命名空间='agent-loop'
设置表单变了='ui-settings-form/changed'#共享设置表单模型.变了 广播，暂存与重读都叫它


@dataclass
class 智能体循环表单:
    '一个命名空间的暂存。字段都是共享模型的'
    模型:设置表单模型

    def 读(自身):
        '这一轮的设置快照'
        return 读表单(自身)

    @classmethod
    def 新建(类,作用域):
        '绑定命名空间，暂存与重读订阅跟着模型走'
        模型=设置表单模型.新建(作用域.上下文,作用域,[设置数字字段('maxParallelToolCalls')])
        return 类(模型=模型)


def 读表单(表单):
    '这一轮要显示的字段视图。渲染期算一次，不缓存'
    模型=表单.模型
    return {
        **外壳(模型),
        'maxParallelToolCalls':字段(模型,'maxParallelToolCalls'),
    }


def 注入(表单):
    '槽位登记用的表单对象，以及四个表单动作'
    return {'表单':表单,**动作(表单.模型)}
