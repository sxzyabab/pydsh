'从导航参数或存下的绑定解析这一页要看的任务'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from .任务标签绑定 import 任务标签绑定

__all__=['任务标签目标','任务标签解析']


@数据类(frozen=True)
class 任务标签目标:
    '右栏这一页要打开的任务：会话标识与任务标识'
    会话标识:str
    任务标识:str


@数据类(frozen=True)
class 任务标签解析:
    '导航有没有给出、导航本身、恢复出来的绑定，以及这一轮实际用的目标'
    已导航:bool
    导航:任务标签目标|None
    已恢复:任务标签目标|None
    参数:任务标签目标|None

    @classmethod
    def 从页面(类,会话标识:str,页:dict,绑定:任务标签绑定)->任务标签解析:
        '有导航就用导航。恢复的页才读绑定，并在那一轮之后丢掉不配的条目'
        参数=页['navigation']['params'] if isinstance(页.get('navigation'),dict) else None
        已导航=参数 is not None
        导航=None
        if isinstance(参数,dict) and 'sessionId' in 参数 and 'id' in 参数:
            导航=任务标签目标(会话标识=参数['sessionId'],任务标识=参数['id'])
        恢复=None if 已导航 else 绑定.读取(会话标识,页)
        if not 已导航:
            绑定.丢掉不配(会话标识,页)
        return 类(
            已导航=已导航,导航=导航,已恢复=恢复,
            参数=导航 if 导航 is not None else 恢复,
        )
