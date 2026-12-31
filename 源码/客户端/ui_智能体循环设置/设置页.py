'智能体循环设置页：摘要一行说明，其余视图画共享设置表单'
from __future__ import annotations
lazy from ..ui_基础界面组件 import 取值字段
lazy from ..ui_基础界面组件 import 插件设置页

__all__=['智能体循环设置']


class 智能体循环设置(插件设置页):
    '智能体循环的设置页：同一步最多同时跑多少个工具调用'
    必需份额=('view','表单','edit','resetField','discard','save')

    def 摘要句(自身)->str:
        '摘要视图那一句说明'
        return '控制 Agent 派发工具调用的方式。'

    def 声明字段(自身,状态:dict)->tuple:
        '表单视图里的并行上限字段'

        def 改上限(文:str):
            '把失焦后的文本交给暂存'
            自身.属性['edit']('maxParallelToolCalls',文)

        def 复上限()->str:
            '恢复并行上限默认，返回该写回输入框的文本'
            return 自身.属性['resetField']('maxParallelToolCalls')
        值=状态['maxParallelToolCalls']
        return (
            ('上限',取值字段,{
                '标识':'plugin-config-agent-loop-parallel',
                '标题':'并行工具调用数',
                '提示':'同一步内最多同时运行多少个可并行的调用。',
                '非法说明':'请填数字；留空表示使用默认值。',
                '数字':True,
                '禁用':not 状态['writable'],
                '文本':值['text'],
                '已覆盖':值['overridden'],
                '非法':值['invalid'],
                '编辑回调':改上限,
                '复位回调':复上限,
            }),
        )
