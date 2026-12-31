'只写的密钥框。非空草稿才能点开明文，换了内容就重新遮住'
from __future__ import annotations
lazy from dataclasses import dataclass
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,input
lazy from ..ui_基础界面组件 import path,svg
lazy from .编辑器页脚 import 样式模块

__all__=['密钥输入规格','密钥输入']

眼睛轮廓=(
    'M1.5 8C2.9 5.25 5.25 3.5 8 3.5'
    'C10.75 3.5 13.1 5.25 14.5 8'
    'C13.1 10.75 10.75 12.5 8 12.5'
    'C5.25 12.5 2.9 10.75 1.5 8Z'
)
眼睛开=(
    眼睛轮廓+
    'M10 8C10 9.1 9.1 10 8 10C6.9 10 6 9.1 6 8'
    'C6 6.9 6.9 6 8 6C9.1 6 10 6.9 10 8Z'
)
眼睛关=眼睛轮廓+'M2.5 2.5L13.5 13.5'


@dataclass(frozen=True)
class 密钥输入规格:
    '''一轮密钥框的只读形状。
    value 缺席或不是字符串时是空串；
    placeholder、aria-label 与 aria-describedby 缺席时都不写；
    aria-invalid、required、disabled 与 autoFocus 缺席时为假；
    onChange 缺席时不回调。'''
    密钥文本:str=''
    占位:object=None
    无障碍名:object=None
    无效:bool=False
    描述于:object=None
    必填:bool=False
    禁用:bool=False
    自动聚焦:bool=False
    变更:可调用=None

    @classmethod
    def 从原始(类,属性:object)->密钥输入规格:
        '外部份额只在这里读一次，缺席语义见本类说明'
        if type(属性) is not dict:
            raise TypeError('密钥输入份额必须是 dict')
        密钥文本=''
        原值=属性['value'] if 'value' in 属性 else None
        if type(原值) is str:
            密钥文本=原值
        return 类(
            密钥文本=密钥文本,
            占位=属性['placeholder'] if 'placeholder' in 属性 else None,
            无障碍名=属性['aria-label'] if 'aria-label' in 属性 else None,
            无效=属性.get('aria-invalid') is True,
            描述于=属性['aria-describedby']
                if 'aria-describedby' in 属性 else None,
            必填=属性.get('required') is True,
            禁用=属性.get('disabled') is True,
            自动聚焦=属性.get('autoFocus') is True,
            变更=属性['onChange'] if 'onChange' in 属性 else None,
        )


class 密钥输入(div):
    '一整颗密钥框。份额读一次，明文由调用方记着，这里只按它选类型'

    def __init__(自身,属性:object,明文:str|None,切换明文:可调用):
        规格=密钥输入规格.从原始(属性)
        揭开=明文 is not None and 明文==规格.密钥文本
        类名='input'
        if len(规格.密钥文本)>0:
            类名='input keyInputFilled'
        框属性={
            'class':类名,'data-dsh-css':样式模块,'data-secret':'',
            'type':'text' if 揭开 else 'password',
            'value':规格.密钥文本,
            'autocomplete':'new-password',
            '已变更时':规格.变更,
        }
        if 规格.占位 != None:
            框属性['placeholder']=str(规格.占位)
        if 规格.无障碍名 != None:
            框属性['aria-label']=str(规格.无障碍名)
        if 规格.描述于 != None:
            框属性['aria-describedby']=str(规格.描述于)
        if 规格.无效 is True:
            框属性['aria-invalid']='true'
        if 规格.必填 is True:
            框属性['required']=True
        if 规格.自动聚焦 is True:
            框属性['data-modal-autofocus']=''#模态层按它挑初始焦点
        if 规格.禁用 is True:
            框属性['disabled']=True
        子=[input(框属性)]
        if len(规格.密钥文本)>0:
            子.append(显示密钥按钮(揭开,规格.禁用,规格.密钥文本,切换明文))
        super().__init__({'class':'keyInput','data-dsh-css':样式模块},*子)


class 显示密钥按钮(button):
    '一颗只换眼睛的按钮。关掉明文时把明文记成 None'

    def __init__(自身,揭开:bool,禁用:bool,取值:str,切换明文:可调用):
        def 点击(_事件:object=None):
            '换一次明文'
            切换明文(None if 揭开 else 取值)

        路径=眼睛关 if 揭开 else 眼睛开
        图=svg({
            'width':'16',
            'height':'16',
            'viewBox':'0 0 16 16',
            'fill':'none',
            'aria-hidden':'true',
        },path({
            'd':路径,
            'fill':'none',
            'stroke':'currentColor',
            'stroke-width':'1.3',
            'stroke-linecap':'round',
        }))
        属性={
            'type':'button',
            'class':'keyToggle',
            'data-dsh-css':样式模块,
            'aria-label':'隐藏密钥' if 揭开 else '显示密钥',
            'aria-pressed':'true' if 揭开 else 'false',
            '被点击时':点击,
        }
        if 禁用 is True:
            属性['disabled']=True
        super().__init__(属性,图)
