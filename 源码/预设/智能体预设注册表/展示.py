"""名册行的展示文案。
出厂预设走界面词典，自写元数据不翻译，界面与宿主读同一处。
"""
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查

if 仅类型检查:
    from .类型 import 智能体预设信息,预设声明
__all__=['内置预设判定工具','预设展示文本','预设展示']

@数据类(frozen=True)
class 文案键:
    '出厂预设在界面词典里的名称键和说明键'
    名称键:str
    说明键:str

@数据类(frozen=True)
class 预设展示:
    '名册条目折成的名称与说明。说明缺席时是 None'
    名称:str
    说明:str|None=None

内置预设文案键={
    'standard':文案键('presetStandardName','presetStandardDescription'),
    'ptc':文案键('presetPtcName','presetPtcDescription'),
    'minimal':文案键('presetMinimalName','presetMinimalDescription'),
    'cordis':文案键('presetCordisName','presetCordisDescription'),
}

class 内置预设判定工具:
    '判断一份预设是不是出厂内置、因而走界面词典'

    @staticmethod
    def 是否内置预设(预设:智能体预设信息|预设声明)->bool:
        '出厂预设不发布名称，标识又在内置表里；自己写了名称的声明自管文案'
        if 预设.名称 not in (None,''):
            return False
        return 预设.标识 in 内置预设文案键

def 预设展示文本(预设:智能体预设信息|预设声明,取文案:可调用)->预设展示:
    '内置标识走词典键，用户自写元数据不翻译。取文案 只接受词典键'
    if 内置预设判定工具.是否内置预设(预设):
        键=内置预设文案键[预设.标识]
        return 预设展示(取文案(键.名称键),取文案(键.说明键))
    名称=预设.标识 if 预设.名称 in (None,'') else 预设.名称
    说明=None if 预设.说明 in (None,'') else 预设.说明
    return 预设展示(名称,说明)
