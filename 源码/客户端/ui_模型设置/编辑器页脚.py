'卡片底部动作条，以及模型分区共用的一份样式'
from __future__ import annotations
lazy from dataclasses import dataclass
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div
lazy from ..ui_基础界面组件 import 开关所有样式 as 开关样式表
lazy from ..ui_基础界面组件 import 复选框所有样式 as 复选框样式表
lazy from .样式_模型分区 import 样式模块,所有样式 as 分区样式

__all__=[
    '编辑器页脚规格','编辑器页脚',
    '模型分区样式','样式模块','所有样式',
]

模型分区样式=(*分区样式,*开关样式表,*复选框样式表)#整包共用一份，另带两个原语的样式
所有样式=模型分区样式


@dataclass(frozen=True)
class 编辑器页脚规格:
    '''一条动作条的只读形状。
    取消文、提交文与提交中文字缺席时用默认文案；
    提交中为真时两个钮一起停，提交文字换成进行中；
    取消与提交回调都必需。'''
    取消文:object=None
    提交文:object=None
    提交中文字:object=None
    提交中:bool=False
    提交禁用:bool=False
    取消:可调用=None
    提交:可调用=None

    @classmethod
    def 从原始(类,属性:object)->编辑器页脚规格:
        '外部份额只在这里读一次，缺席语义见本类说明'
        if type(属性) is not dict:
            raise TypeError('编辑卡页脚份额必须是 dict')
        for 键名 in ('onCancel','onSubmit'):
            if 属性.get(键名) is None:
                raise ValueError('编辑卡页脚份额缺少 '+键名)
        return 类(
            取消文=属性['cancelLabelKey'] if 'cancelLabelKey' in 属性 else None,
            提交文=属性['submitLabelKey'] if 'submitLabelKey' in 属性 else None,
            提交中文字=属性['submitBusyLabelKey'] if 'submitBusyLabelKey' in 属性 else None,
            提交中=属性.get('busy') is True,
            提交禁用=属性.get('submitDisabled') is True,
            取消=属性['onCancel'],
            提交=属性['onSubmit'],
        )

    def 取消文案(自身)->str:
        '取消钮上的字'
        return '取消' if 自身.取消文 is None else 自身.取消文

    def 提交文案(自身)->str:
        '提交钮上的字。提交在飞时是进行中'
        if 自身.提交中 is True:
            return '保存中…' if 自身.提交中文字 is None else 自身.提交中文字
        return '保存' if 自身.提交文 is None else 自身.提交文


class 编辑器页脚(div):
    '左边取消，右边提交。提交在飞时两个钮一起停，提交文字换成进行中'

    @staticmethod
    def 收事件(回调:可调用)->可调用:
        '桥把事件一并交来，动作本身不收参数'
        def 点击(_事件:object=None):
            '转给这一轮的动作'
            回调()
        return 点击

    def __init__(自身,属性:object):
        规格=编辑器页脚规格.从原始(属性)
        取消属性={
            'type':'button',
            'class':'secondaryButton',
            'data-dsh-css':样式模块,
            '被点击时':自身.收事件(规格.取消),
        }
        if 规格.提交中 is True:
            取消属性['disabled']=True
        提交属性={
            'type':'button',
            'class':'primaryButton',
            'data-dsh-css':样式模块,
            '被点击时':自身.收事件(规格.提交),
        }
        if 规格.提交禁用 is True:
            提交属性['disabled']=True
        super().__init__({'class':'editorActions','data-dsh-css':样式模块},
            button(取消属性,规格.取消文案()),
            button(提交属性,规格.提交文案()),
        )
