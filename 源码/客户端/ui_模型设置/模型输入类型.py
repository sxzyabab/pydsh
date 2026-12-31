'文本和图片两种输入。还没覆盖时先显示继承来的类型'
from __future__ import annotations
lazy from dataclasses import dataclass
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import div,fieldset,legend
lazy from ..ui_基础界面组件 import 复选框标记
lazy from .编辑器页脚 import 样式模块

__all__=['种类表','模型输入类型规格','输入类型']

种类表=('text','image')


@dataclass(frozen=True)
class 模型输入类型规格:
    '''一行模型输入类型的只读形状。
    已选 是这一行最终生效的种类，缺席或空时只有文本；
    字段缺席时是 input；
    disabled 缺席时不禁用；
    position 缺席时无障碍名不带序号；
    onChange 必需，收到的是新的已选元组。'''
    已选:tuple=('text',)
    字段:str='input'
    禁用:bool=False
    位置:object=None
    变更:可调用=None

    @classmethod
    def 从原始(类,属性:object)->模型输入类型规格:
        '外部份额只在这里读一次，缺席语义见本类说明'
        if type(属性) is not dict:
            raise TypeError('模型输入类型份额必须是 dict')
        字段=属性['field'] if 'field' in 属性 else None
        if type(字段) is not str:
            字段='input'
        已选=None
        直接=属性['已选'] if '已选' in 属性 else None
        if type(直接) is list or type(直接) is tuple:
            if len(直接)>0:
                已选=tuple(直接)
        if 已选 is None:
            回退=属性['fallback'] if 'fallback' in 属性 else None
            if type(回退) is list or type(回退) is tuple:
                if len(回退)>0:
                    已选=tuple(回退)
        if 已选 is None:
            已选=('text',)
        if 属性.get('onChange') is None:
            raise ValueError('模型输入类型份额缺少 onChange')
        return 类(
            已选=已选,
            字段=字段,
            禁用=属性.get('disabled') is True,
            位置=属性['position'] if 'position' in 属性 else None,
            变更=属性['onChange'],
        )

    def 只剩(自身,种类:str)->bool:
        '这一格已经是唯一选中项。再取消就没得选了'
        return len(自身.已选)==1 and 种类 in 自身.已选

    def 造变更(自身,种类:str)->可调用:
        '这一格的勾选回调。按 种类表 的顺序交回去'
        def 变更(勾:object):
            '收到页面上的勾选态'
            下一选=[]
            for 项 in 种类表:
                if 项==种类:
                    if 勾 is True:
                        下一选.append(项)
                elif 项 in 自身.已选:
                    下一选.append(项)
            自身.变更(tuple(下一选))
        return 变更


class 输入类型(fieldset):
    '一组输入类型：标题与两颗复选框。勾选完全受控，整棵每轮重建'

    def __init__(自身,属性:object):
        规格=模型输入类型规格.从原始(属性)
        标题='输入类型'
        if 规格.位置 != None:
            标题=标题+' '+str(规格.位置)
        盒内=[]
        for 种类 in 种类表:
            文本='文本' if 种类=='text' else '图片'
            盒内.append(复选框标记(
                文本,种类 in 规格.已选,
                规格.禁用 or 规格.只剩(种类),
                变更=规格.造变更(种类)))
        super().__init__({
            'class':'modelInputTypes',
            'data-dsh-css':样式模块,
            'aria-label':标题,
        },
            legend({'class':'modelFieldLabel','data-dsh-css':样式模块},
                '输入类型'),
            div({'class':'modelInputChoices','data-dsh-css':样式模块},
                *盒内),
        )
