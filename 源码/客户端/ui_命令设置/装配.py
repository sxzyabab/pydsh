'终端设置插件：任一执行器被服务时登记设置页'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import 设置页
lazy from .表单 import 终端表单,终端表单工具,bash命名空间,pwsh命名空间
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['设置页','命令设置界面插件']


class 命令设置界面插件:
    'Host 服务 bash-sandbox 或 pwsh-sandbox 期间，把本页登记进 plugins.item'
    依赖=['slots','configForms']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        bash表单=终端表单.新建(上下文.configForms.get(bash命名空间))
        pwsh表单=终端表单.新建(上下文.configForms.get(pwsh命名空间))

        def 订表单()->可调用:
            '两条表单的作用域订阅跟着插件走'
            def 拆():
                '释放两份暂存'
                bash表单.模型.拆除()
                pwsh表单.模型.拆除()
            return 拆
        上下文.副作用(订表单,'ui-settings-shell: form subscriptions')

        def 挂页(已服务:set)->可调用:
            '任一执行器在服务里时注入插件页'
            def 登记()->object:
                '登记 plugins.item'
                def 标签()->str:
                    '页标题'
                    return '终端'

                def 注入份额(*位置参数:object)->dict:
                    '当前服务里有 PowerShell 就用它，否则用 POSIX'
                    表单=pwsh表单 if pwsh命名空间 in 已服务 else bash表单
                    return 终端表单工具.注入(表单)
                return 上下文.slots.register({
                    'name':'plugins.item',
                    'id':'shell',
                    'order':40,
                    'label':标签,
                    'inject':注入份额,
                },设置页.终端设置)
            return 上下文.slots.inject('plugins.item',登记)

        def 监视()->可调用:
            '任一执行器命名空间出现在镜像里才挂上本页'
            return 上下文.configForms.在已提供期间(
                [bash命名空间,pwsh命名空间],
                挂页,
            )
        上下文.副作用(监视,'ui-settings-shell: page')

default=命令设置界面插件
