'智能体循环设置插件：命名空间被服务时登记设置页'
from . import 设置页
from .表单 import 智能体循环表单,注入,智能体循环命名空间
from ..ui_基础界面组件 import 拆除

__all__=['设置页','智能体循环设置界面插件']


class 智能体循环设置界面插件:
    'Host 服务 agent-loop 命名空间期间，把本页登记进 plugins.item'
    依赖=['slots','configForms']

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        表单=智能体循环表单.新建(上下文.configForms.get(智能体循环命名空间))

        def 订表单():
            '表单的作用域订阅跟着插件走'
            def 拆():
                '释放表单暂存'
                拆除(表单.模型)
            return 拆
        上下文.副作用(订表单,'ui-settings-agent-loop: form subscription')

        def 挂页(已服务):
            '命名空间被服务时注入插件页'
            def 登记():
                '登记 plugins.item'
                def 标签():
                    '页标题'
                    return 'Agent 循环'

                def 注入份额(*位置参数):
                    '把这一轮的快照与动作交给设置页'
                    return 注入(表单)
                return 上下文.slots.register({
                    'name':'plugins.item',
                    'id':'agent-loop',
                    'order':30,
                    'label':标签,
                    'inject':注入份额,
                },设置页.智能体循环设置)
            return 上下文.slots.inject('plugins.item',登记)

        def 监视():
            'agent-loop 出现在镜像里才挂上本页'
            return 上下文.configForms.在已提供期间(
                [智能体循环命名空间],
                挂页,
            )
        上下文.副作用(监视,'ui-settings-agent-loop: page')

default=智能体循环设置界面插件
