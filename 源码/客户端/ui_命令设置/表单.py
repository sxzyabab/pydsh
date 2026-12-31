'终端设置的表单暂存。两个执行器各一份共享模型'
from __future__ import annotations
lazy from dataclasses import dataclass
lazy from ..ui_基础界面组件 import (
    设置表单模型,字段规格,
)

__all__=['bash命名空间','pwsh命名空间','终端表单','终端表单工具','设置表单变了']

bash命名空间='bash-sandbox'#非 Windows 基础包组装的 POSIX 执行器入口
pwsh命名空间='pwsh-sandbox'#Windows 基础包组装的 PowerShell 执行器入口
设置表单变了='ui-settings-form/changed'#共享设置表单模型.变了 广播，暂存与重读都叫它


@dataclass
class 终端表单:
    '一个执行器命名空间的暂存'
    模型:设置表单模型

    def 读(自身)->dict:
        '这一轮的设置快照'
        return 终端表单工具.读表单(自身)

    @classmethod
    def 新建(类,作用域:object)->终端表单:
        '绑定命名空间，暂存与重读订阅跟着模型走'
        模型=设置表单模型.新建(
            作用域.上下文,作用域,
            [字段规格.数字字段('timeoutMs'),字段规格.数字字段('maxOutputBytes')],
        )
        return 类(模型=模型)


class 终端表单工具:
    '终端设置表单的读取与槽位注入'

    @staticmethod
    def 读表单(表单:终端表单)->dict:
        '这一轮要显示的字段视图。渲染期算一次，不缓存'
        模型=表单.模型
        return {
            **模型.外壳(),
            'timeoutMs':模型.字段('timeoutMs'),
            'maxOutputBytes':模型.字段('maxOutputBytes'),
        }

    @staticmethod
    def 注入(表单:终端表单)->dict:
        '槽位登记用的表单对象，以及四个表单动作'
        return {'表单':表单,**表单.模型.动作()}
