'会话页眉上的只读子智能体说明'
from __future__ import annotations
lazy from pywebbridge.元素 import div,span,strong,text
lazy from ..ui_基础界面组件 import 组件
lazy from .样式_只读撰写器 import 样式模块,所有样式

__all__=['只读撰写器','样式模块','所有样式']


class 只读撰写器(组件):
    '说明为何普通撰写器不可用'
    必需份额=('matched',)
    __样式表__=所有样式

    def 渲染(自身)->object:
        '一次性、未知模式、父会话离线各一句中文'
        原因=自身.属性['matched']['reason']
        一次性=原因=='one-shot'
        if 一次性:
            标题='一次性子智能体记录'
        else:
            标题='此子智能体暂时只读'
        if 原因=='unknown':
            正文='读取子会话后才能确定是否可继续。'
        elif 一次性:
            正文='一次性任务不支持后续消息，可在这里查看完整执行记录。'
        else:
            正文='父会话当前不在线，重新打开父会话后即可继续发送消息。'
        return div({
            'class':'frame',
            'data-dsh-css':样式模块,
            'role':'status',
        },strong({},text(标题)),span({},text(正文)))
