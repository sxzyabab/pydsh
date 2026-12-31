'原会话能不能打开，以及行上显示的名字'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ....工作区.工作区 import 工作区列表

__all__=['会话链接状态','会话标签','会话标签值']


@数据类(frozen=True)
class 会话标签值:
    '行上显示的名字，以及这个名字是不是会话标题'
    文本:str
    有标题:bool


def 会话链接状态(标识:str,会话:dict,工作区:工作区列表)->str:
    '不激活、不恢复。成员以宿主列表 ids 为准'
    if 会话.get('phase')=='pending':
        return 'loading'
    if 标识 in 工作区.归档会话标识:
        return 'archived'
    if 标识 not in 会话.get('ids',[]):
        return 'unavailable'
    return 'available'


def 会话标签(标识:str,会话:dict)->会话标签值:
    '有标题用标题，否则用会话标识，保证不是空串'
    行=会话.get('byId',{}).get(标识)
    标题=None if 行 is None else 行.get('title')
    if 标题 is None or str(标题).strip()=='':
        return 会话标签值(文本=标识,有标题=False)
    return 会话标签值(文本=标题,有标题=True)
