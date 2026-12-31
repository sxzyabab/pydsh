'DeepSeek 适配器的模型目录。标识和名称在行上，容量在展开里'
from __future__ import annotations
lazy from dataclasses import dataclass
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import button,div,p,section,span
if 仅类型检查:
    from .模型推理强度 import 推理条目
lazy from ..ui_基础界面组件 import 图标
lazy from .模型表行 import 模型行,模型行数据,模型草稿,模型表编辑,容量文本工具
lazy from .编辑器页脚 import 样式模块

__all__=[
    'DeepSeek模型编辑器规格','模型目录编辑','模型目录节',
]


@dataclass(frozen=True)
class DeepSeek模型编辑器规格:
    '''DeepSeek 模型目录的只读形状。
    models 缺席或不是列表时是空草稿；
    overridden 缺席时为假；
    disabled 缺席时不禁用；
    onReset 缺席时没有恢复默认；
    onChange 必需，收到新的模型草稿；
    defaultContextWindow 与 defaultMaxTokens 缺席时占位用默认提示。'''
    模型列表:模型草稿=模型草稿()
    已覆盖:bool=False
    禁用:bool=False
    重置:object=None
    变更:可调用=None
    默认上下文窗口:object=None
    默认最大输出:object=None

    @classmethod
    def 从原始(类,属性:object)->DeepSeek模型编辑器规格:
        '外部份额只在这里读一次，缺席语义见本类说明'
        if type(属性) is not dict:
            raise TypeError('DeepSeek 模型编辑器份额必须是 dict')
        模型表=属性['models'] if 'models' in 属性 else ()
        if type(模型表) is not list and type(模型表) is not tuple:
            模型表=()
        if 属性.get('onChange') is None:
            raise ValueError('DeepSeek 模型编辑器份额缺少 onChange')
        return 类(
            模型列表=模型草稿.从原始(模型表),
            已覆盖=属性.get('overridden') is True,
            禁用=属性.get('disabled') is True,
            重置=属性['onReset'] if 'onReset' in 属性 else None,
            变更=属性['onChange'],
            默认上下文窗口=属性['defaultContextWindow'] if 'defaultContextWindow' in 属性 else None,
            默认最大输出=属性['defaultMaxTokens'] if 'defaultMaxTokens' in 属性 else None,
        )


class 模型目录节(section):
    'DeepSeek 目录整块：目录头、每一行与添加钮'

    def __init__(自身,编辑:模型目录编辑,规格:DeepSeek模型编辑器规格):
        题组=div(
            {'class':'modelCatalogHeading','data-dsh-css':样式模块},
            span({'class':'modelCatalogTitle','data-dsh-css':样式模块},
                '模型目录'),
            span({'class':'modelCatalogMeta','data-dsh-css':样式模块},
                '已自定义模型目录' if 规格.已覆盖 is True
                else '正在使用适配器默认模型'),
        )
        头子=[题组]
        if 规格.已覆盖 is True and 规格.重置 is not None:
            复属性={
                'type':'button',
                'class':'linkButton',
                'data-dsh-css':样式模块,
                '被点击时':规格.重置,
            }
            if 规格.禁用 is True:
                复属性['disabled']=True
            头子.append(button(复属性,'恢复默认模型'))
        子=[div({'class':'modelListHead','data-dsh-css':样式模块},*头子)]
        #目录是空的时，选择器里不会出现模型，目录外的 ID 仍能直接发
        行节点=[]
        序号=0
        for 行 in 规格.模型列表.行列:
            行节点.append(模型行(编辑.计算行属性(规格,行,序号)))
            序号=序号+1
        if len(行节点)==0:
            子.append(p({'class':'modelEmpty','data-dsh-css':样式模块},
                '模型选择器中将不显示任何模型；目录外 ID 仍可直接发送。'))
        else:
            子.append(div({'class':'modelList','data-dsh-css':样式模块},
                *行节点))
        加属性={
            'type':'button',
            'class':'addModelButton',
            'data-dsh-css':样式模块,
            '被点击时':编辑.点击_添加按钮,
        }
        if 规格.禁用 is True:
            加属性['disabled']=True
        加子=[]
        加图=图标('plus-16',{'size':14})
        if 加图 is not None:
            加子.append(加图)
        加子.append('添加模型')
        子.append(button(加属性,*加子))
        super().__init__({
            'class':'modelCatalog',
            'data-dsh-css':样式模块,
            'aria-label':'模型目录',
        },*子)


class 模型目录编辑:
    '''DeepSeek 目录的展开与容量原文。
    不是组件：目录长在持有它的那张卡里，卡一刷新就按这里的状态重画整块。'''

    def __init__(自身,刷新:可调用):
        '展开与容量原文都记在表编辑上，刷新由持有它的那张卡给'
        自身.表=模型表编辑(刷新)
        自身.属性=None#这一轮画过的份额，供不在闭包里的动作读

    def 新建目录节(自身,属性:dict)->模型目录节:
        '记下这一轮的份额，交出目录整棵'
        自身.属性=属性
        return 模型目录节(自身,DeepSeek模型编辑器规格.从原始(属性))

    def 计算行属性(自身,规格:DeepSeek模型编辑器规格,行:模型行数据,序号:int)->dict:
        '这一行要的字段与动作'
        return {
            'model':行,
            'position':序号+1,
            'inputField':'inputModalities',
            'expanded':自身.表.展开(序号),
            'disabled':规格.禁用,
            'reasoningLevels':(),
            'contextWindow':{
                'value':自身.表.容量文本(序号,行,'contextWindow'),
                'placeholder':容量文本工具.占位(规格.默认上下文窗口),
                'onChange':自身.造改容量(规格,序号,'contextWindow'),
            },
            'maxTokens':{
                'value':自身.表.容量文本(序号,行,'maxTokens'),
                'placeholder':容量文本工具.占位(规格.默认最大输出),
                'onChange':自身.造改容量(规格,序号,'maxTokens'),
            },
            'onFieldChange':自身.造改字段(规格,序号),
            'onIdBlur':自身.造标识离开(规格,序号),
            'onInputChange':自身.造改输入(规格,序号),
            'onReasoningChange':自身.造改推理(规格,序号),
            'onToggle':自身.造切换(序号),
            'onRemove':自身.造移除(规格,序号),
        }

    def 造改容量(自身,规格:DeepSeek模型编辑器规格,序号:int,字段:str)->可调用:
        '记下原文，并把解析结果写进行'
        def 改容量(文本:str):
            '收到键入原文'
            自身.表.记容量(序号,字段,文本)
            规格.变更(规格.模型列表.改字段(
                序号,字段,容量文本工具.解析(文本)))
        return 改容量

    def 造改字段(自身,规格:DeepSeek模型编辑器规格,序号:int)->可调用:
        '字段为空就从行里拿掉'
        def 改字段(字段名:str,取值:object):
            '写入一个字段'
            规格.变更(规格.模型列表.改字段(序号,字段名,取值))
        return 改字段

    def 造标识离开(自身,规格:DeepSeek模型编辑器规格,序号:int)->可调用:
        '首尾空白去掉后再写回'
        def 标识离开(值:str):
            '标识失焦'
            修剪=值.strip()
            if 修剪!=值:
                规格.变更(规格.模型列表.改字段(序号,'id',修剪))
        return 标识离开

    def 造改输入(自身,规格:DeepSeek模型编辑器规格,序号:int)->可调用:
        '整行替换，保留这一行以外的模型'
        def 改输入(已选:tuple):
            '收到新的输入类型'
            行=规格.模型列表.取(序号)
            if 行 is None:
                return
            规格.变更(规格.模型列表.换行(
                序号,行.写输入类型('inputModalities',已选)))
        return 改输入

    def 造改推理(自身,规格:DeepSeek模型编辑器规格,序号:int)->可调用:
        '写入或去掉 reasoningEfforts'
        def 改推理(条目:推理条目|None):
            '收到新的推理档位'
            行=规格.模型列表.取(序号)
            if 行 is None:
                return
            if 条目 is None:
                规格.变更(规格.模型列表.换行(序号,行.删('reasoningEfforts')))
                return
            规格.变更(规格.模型列表.换行(
                序号,行.设('reasoningEfforts',条目.成字典())))
        return 改推理

    def 造切换(自身,序号:int)->可调用:
        '开着就收，收着就开'
        def 切换():
            '点模型选项'
            自身.表.切换展开(序号)
        return 切换

    def 造移除(自身,规格:DeepSeek模型编辑器规格,序号:int)->可调用:
        '删行后，后面的缓冲和展开行号减一'
        def 移除():
            '点删除模型'
            自身.表.行删后移(序号)
            规格.变更(规格.模型列表.删行(序号))
        return 移除

    def 点击_添加按钮(自身,事件:object=None):
        '末尾加一行空标识'
        规格=DeepSeek模型编辑器规格.从原始(自身.属性)
        规格.变更(规格.模型列表.加行(模型行数据.空行()))
