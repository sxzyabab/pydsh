'文本和图片两种输入。还没覆盖时先显示继承来的类型'
from dataclasses import dataclass
from collections.abc import Callable as 可调用
from pywebbridge.元素 import div,fieldset,legend
from ..ui_基础界面组件 import 复选框标记
from .编辑器页脚 import 样式模块

__all__=['模型输入类型规格','读模型输入类型规格','输入类型']

种类表=('text','image')


@dataclass(frozen=True)
class 模型输入类型规格:
    '''一行模型输入类型的只读形状。
    已选 直接给出时优先，否则读 model 里的字段；
    字段已选或多选时用它，否则用 fallback，两者都没有就是只有文本；
    字段缺席时是 input；
    disabled 缺席时不禁用；
    position 缺席时无障碍名不带序号；
    onChange 必需，收到的是新的已选元组。'''
    已选:tuple=('text',)
    字段:str='input'
    禁用:bool=False
    位置:object=None
    变更:可调用=None


def 读模型输入类型规格(属性):
    '外部份额只在这里读一次，缺席语义见 模型输入类型规格'
    if type(属性) is not dict:
        raise TypeError('模型输入类型份额必须是 dict')
    模型=属性.get('model')
    if type(模型) is not dict:
        模型={}
    字段=属性.get('field')
    if type(字段) is not str:
        字段='input'
    已选=None
    直接=属性.get('已选')
    if type(直接) is list or type(直接) is tuple:
        if len(直接)>0:
            已选=tuple(直接)
    if 已选 is None:
        现有=模型.get(字段)
        if type(现有) is list or type(现有) is tuple:
            if len(现有)>0:
                已选=tuple(现有)
    if 已选 is None:
        回退=属性.get('fallback')
        if type(回退) is list or type(回退) is tuple:
            if len(回退)>0:
                已选=tuple(回退)
    if 已选 is None:
        已选=('text',)
    if 属性.get('onChange') is None:
        raise ValueError('模型输入类型份额缺少 onChange')
    return 模型输入类型规格(
        已选=已选,
        字段=字段,
        禁用=属性.get('disabled') is True,
        位置=属性.get('position'),
        变更=属性['onChange'],
    )


class 输入类型(fieldset):
    '一组输入类型：标题与两颗复选框。勾选完全受控，整棵每轮重建'

    def __init__(自身,属性):
        规格=读模型输入类型规格(属性)
        标题='输入类型'
        if 规格.位置 != None:
            标题=标题+' '+str(规格.位置)
        盒内=[]
        for 种类 in 种类表:
            文本='文本' if 种类=='text' else '图片'
            勾着=种类 in 规格.已选
            只剩=len(规格.已选)==1 and 勾着
            盒内.append(复选框标记(
                文本,勾着,规格.禁用 or 只剩,变更=计算变更回调(规格,种类)))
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


def 计算变更回调(规格,种类):
    '这一格的勾选回调。按 种类表 的顺序交回去'
    def 变更(勾):
        '收到页面上的勾选态'
        下一选=[]
        for 项 in 种类表:
            if 项==种类:
                if 勾 is True:
                    下一选.append(项)
            elif 项 in 规格.已选:
                下一选.append(项)
        规格.变更(tuple(下一选))
    return 变更
