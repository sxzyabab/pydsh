'卡片底部动作条，以及模型分区共用的一份样式'
from pywebbridge.元素 import button,div
from ..ui_基础界面组件 import 开关所有样式 as 开关样式表
from ..ui_基础界面组件 import 复选框所有样式 as 复选框样式表
from .样式_模型分区 import 样式模块,所有样式 as 分区样式

__all__=[
    '编辑器页脚',
    '模型分区样式','样式模块','样式标识','所有样式',
]

样式标识='模型分区样式'
模型分区样式=(*分区样式,*开关样式表,*复选框样式表)#整包共用一份，另带两个原语的样式
所有样式=模型分区样式


def 计算收事件(回调):
    '桥把事件一并交来，动作本身不收参数'
    def 点击(_事件=None):
        '转给这一轮的动作'
        回调()
    return 点击


class 编辑器页脚(div):
    '左边取消，右边提交。提交在飞时两个钮一起停，提交文字换成进行中'

    def __init__(自身,属性):
        if type(属性) is not dict:
            raise TypeError('编辑卡页脚份额必须是 dict')
        for 键名 in ('onCancel','onSubmit'):
            if 属性.get(键名) is None:
                raise ValueError('编辑卡页脚份额缺少 '+键名)
        取消文=属性.get('cancelLabelKey')
        提交文=属性.get('submitLabelKey')
        提交中文字=属性.get('submitBusyLabelKey')
        提交中=属性.get('busy') is True
        取消属性={
            'type':'button',
            'class':'secondaryButton',
            'data-dsh-css':样式模块,
            '被点击时':计算收事件(属性['onCancel']),
        }
        if 提交中 is True:
            取消属性['disabled']=True
        提交属性={
            'type':'button',
            'class':'primaryButton',
            'data-dsh-css':样式模块,
            '被点击时':计算收事件(属性['onSubmit']),
        }
        if 属性.get('submitDisabled') is True:
            提交属性['disabled']=True
        if 提交中 is True:
            提交文='保存中…' if 提交中文字 is None else 提交中文字
        else:
            提交文='保存' if 提交文 is None else 提交文
        super().__init__({'class':'editorActions','data-dsh-css':样式模块},
            button(取消属性,'取消' if 取消文 is None else 取消文),
            button(提交属性,提交文),
        )
