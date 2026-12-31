'引导步的模态外壳：挡住后面的应用根，步骤自己放正文和动作'
from __future__ import annotations
lazy from dataclasses import dataclass
lazy from pywebbridge.元素 import div,h2
lazy from ..ui_基础界面组件 import 模态样式表
lazy from ..ui_基础界面组件 import 模态样式模块
lazy from .样式_引导模态 import 样式模块,所有样式 as 引导样式表

__all__=[
    '引导模态规格','引导模态','所有样式',
]

所有样式=(*模态样式表,*引导样式表)#引导模态是纯描述，模态那层的样式要由用它的包注册


@dataclass(frozen=True)
class 引导模态规格:
    '''一步引导的只读形状。
    title 缺席或不是字符串时是空串；
    focusTitle 缺席时为假，只在标题上留可聚焦标记；
    children 缺席时没有正文，列表展开成元组。'''
    标题:str=''
    聚焦标题:bool=False
    正文:tuple=()

    @classmethod
    def 从原始(类,属性:object)->引导模态规格:
        '外部份额只在这里读一次，缺席语义见本类说明'
        if type(属性) is not dict:
            raise TypeError('引导模态份额必须是 dict')
        标题=属性.get('title')
        if type(标题) is not str:
            标题=''
        正文=()
        子=属性.get('children')
        if type(子) is list or type(子) is tuple:
            正文=tuple(子)
        elif 子 != None:
            正文=(子,)
        return 类(
            标题=标题,
            聚焦标题=属性.get('focusTitle') is True,
            正文=正文,
        )


class 引导模态(div):
    '遮罩与对话框整棵。role 与 aria-modal 让模态层认得出这一层'

    def __init__(自身,属性:object):
        规格=引导模态规格.从原始(属性)
        标题属性={'class':'title','data-dsh-css':样式模块}
        if 规格.聚焦标题 is True:
            #模态层的初始焦点认这个标记，没有它焦点落在第一颗钮上
            标题属性['tabindex']='-1'
            标题属性['data-modal-autofocus']=''
        对话属性={
            'class':'dialog 引导对话框',
            'data-dsh-css':模态样式模块,
            'role':'dialog',
            'aria-modal':'true',
            'tabindex':'-1',
        }
        if 规格.标题!='':
            对话属性['aria-label']=规格.标题
        super().__init__({'class':'root','data-dsh-css':模态样式模块},
            div({'class':'mask','data-dsh-css':模态样式模块,
                'aria-hidden':'true'}),
            div(对话属性,
                div({'class':'引导内容','data-dsh-css':模态样式模块},
                    div({'class':'content','data-dsh-css':样式模块},
                        h2(标题属性,规格.标题),
                        div({'class':'body','data-dsh-css':样式模块},
                            *规格.正文),
                    ),
                ),
            ),
        )
