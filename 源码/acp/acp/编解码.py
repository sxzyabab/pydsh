'智能体框架生命周期与仅自动化 ACP 线路之间的纯翻译'
from __future__ import annotations
from .内容 import 文本提示,资源链接提示,资源链接文本

__all__=['回合结束到停止原因','ACP提示转文本','提示含不受支持内容']

def 回合结束到停止原因(种类:object)->str:
    '把框架回合结束种类映射到 ACP 的终态原因'
    if 种类=='completed':
        return 'end_turn'
    if 种类=='max-tokens':
        return 'max_tokens'
    if 种类=='aborted':
        return 'end_turn'
    if 种类=='interrupted':
        return 'cancelled'
    if 种类=='blocked' or 种类=='error':
        return 'end_turn'
    return 'end_turn'

def ACP提示转文本(提示:list)->str:
    '文本块按原文拼接。资源链接走内容里的那一处写法'
    片段列表=[]
    for 块 in 提示:
        if isinstance(块,文本提示):
            片段列表.append(块.文本)
        elif isinstance(块,资源链接提示):
            片段列表.append(资源链接文本(块))
    return ''.join(片段列表)

def 提示含不受支持内容(提示:list)->bool:
    '任一块既非文本也非资源链接时为真'
    for 块 in 提示:
        if not isinstance(块,文本提示) and not isinstance(块,资源链接提示):
            return True
    return False
