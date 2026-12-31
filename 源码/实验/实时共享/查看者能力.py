'这一页被明确授予的那一档。读不到就停在 view'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
__all__=['会话模式','查看者能力','读会话模式','读查看者能力']

会话模式=['view','write']
已知模式=set(会话模式)


@数据类
class 查看者能力:
    '一次 context 回答授予的档。未确认时界面照实说'
    模式:str='view'
    原因:str|None=None
    未确认:bool=False


def 读文本(来源:object,字段名:str)->str|None:
    '非空字符串才算数'
    if not isinstance(来源,dict):
        return None
    文本=来源.get(字段名)
    if isinstance(文本,str) and 文本!='':
        return 文本
    return None


def 读会话模式(原文:object)->str|None:
    'fork-readonly 归到 view。不认识的档没有'
    if 原文=='fork-readonly':
        return 'view'
    if isinstance(原文,str) and 原文 in 已知模式:
        return 原文
    return None


def 读模式(能力:object)->查看者能力:
    '没有 sessionMode 的旧宿主停在 view。不认识的档也停在 view'
    分叉=能力.get('fork') if isinstance(能力,dict) else None
    分叉记录=分叉 if isinstance(分叉,dict) else None
    原因=读文本(能力,'sessionModeReason')
    if 原因 is None:
        原因=读文本(分叉记录,'reason')
    报出=None if not isinstance(能力,dict) else 能力.get('sessionMode')
    指名=读会话模式(报出)
    结果=查看者能力()
    if 原因 is not None:
        结果.原因=原因
    if 指名 is not None:
        结果.模式=指名
    return 结果


def 读查看者能力(上下文:object)->查看者能力:
    '读不了的回答带着未确认，档仍是 view'
    if not isinstance(上下文,dict) or not isinstance(上下文.get('capabilities'),dict):
        return 查看者能力(未确认=True)
    return 读模式(上下文['capabilities'])
