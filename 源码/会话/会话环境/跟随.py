'''会话跟随的环境里，哪些目录算它的「其余目录」。

只看注册表当前记录，不持有状态也不做 I/O。'''
from __future__ import annotations

__all__=['其余目录']


def 其余目录(注册表:object,环境标识:str,会话目录:str|None)->tuple:
    '''列出该环境里除会话起始目录之外的目录，按环境顺序。

    没有工作区注册表，或环境已不在注册表里时，交回空表。'''
    if 注册表 is None:
        return ()
    环境表=注册表.环境表()
    记录=环境表.get(环境标识)
    if 记录 is None:
        return ()
    资源=记录['resources']
    return tuple(
        项['path'] for 项 in 资源 if 项['path']!=会话目录
    )
