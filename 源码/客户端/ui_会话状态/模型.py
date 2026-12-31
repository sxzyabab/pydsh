'界面这边的阅读记录副本。标记的响应不改这份副本，下一帧基线或变更才改'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类,field as 字段
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['阅读状态','阅读模型']


@数据类
class 阅读状态:
    '按会话的阅读记录与基线是否就绪'
    记录:dict=字段(default_factory=dict)
    就绪:bool=False


class 阅读模型:
    '有基线才能写。断线时留下上次的记录，但不再允许标记'
    def __init__(自身,上下文:上下文,标记:可调用):
        '标记是宿主 sessionStatus.mark。变化用 context 广播'
        自身.上下文=上下文
        自身.状态=阅读状态()
        自身.标记接口=标记

    def 读快照(自身)->阅读状态:
        '当前阅读状态。两次变化之间是同一个对象'
        return 自身.状态

    def 替换(自身,项列表:list):
        '新连接的完整基线'
        表={}
        for 项 in 项列表:
            表[项['sessionId']]=项
        自身.状态.记录=表
        自身.状态.就绪=True
        自身.上下文.广播('session-status/reading-changed')

    def 接受(自身,记录条目:dict):
        '按顺序收下一条已经提交的整份记录'
        自身.状态.记录[记录条目['sessionId']]=记录条目
        自身.上下文.广播('session-status/reading-changed')

    def 断开(自身):
        '留下上次的记录，直到新基线来了才能再写'
        自身.状态.就绪=False
        自身.上下文.广播('session-status/reading-changed')

    def 标记(自身,会话标识:str,未读:bool):
        '按界面已知的最近结束回合去标已读或未读，不先改本地副本'
        记录=自身.状态.记录.get(会话标识)
        到=记录['completedTurn'] if isinstance(记录,dict) else 0
        if 未读:
            动作={'type':'unread'}
        else:
            动作={'type':'read','throughTurn':到}
        自身.发送(会话标识,动作)

    def 确认(自身,会话标识:str,到回合:int,清手动:bool):
        '可见主视图确认已经出现在正文里的回合。换进这个会话时清掉手动未读'
        if 清手动:
            动作={'type':'read','throughTurn':到回合}
        else:
            动作={'type':'acknowledge','throughTurn':到回合}
        自身.发送(会话标识,动作)

    def 发送(自身,会话标识:str,动作:dict):
        '没有基线就拒绝。宿主拒绝时原样抛出'
        if 自身.状态.就绪 is not True:
            raise RuntimeError('阅读状态还不可用。重新加载页面后再连接。')
        自身.标记接口(会话标识,动作)
