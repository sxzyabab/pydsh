'侧边会话在关掉最后一个可见页签时，如果自己一条使用记录都没有，就静默归档'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...内核.会话 import 插件记录工具
lazy from .异常 import 侧边会话未找到错误
lazy from .投影 import 侧边标记名
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件

__all__=['是使用事件','归档无用的侧边会话']

使用事件类型=frozenset(('turn/start','user/message','command/run'))


def 是使用事件(事件:会话事件)->bool:
    '分叉之后的这一条算不算真的用过：开始的回合、用户消息、命令与压缩'
    类型=事件.类型
    if 类型 in 使用事件类型:
        return True
    if 类型=='agent/inbox/spliced':
        插入=事件.数据.get('inserted') or []
        for 消息 in 插入:
            来源=消息.get('source') if isinstance(消息,dict) else None
            if isinstance(来源,dict) and 来源.get('kind')=='user':
                return True
        return False
    return 类型.startswith('compaction/')


def 读自有事件(上下文:上下文,子标识:str)->list:
    '子会话分叉之后自己写的事件。在线取活动日志，冷却只读一份不投影的观察'
    在线=上下文.sessions.获取(子标识)
    if 在线 is not None:
        return list(在线.ownEvents())
    观测=上下文.sessionQuery.observeSession(子标识,{'projectionMode':'none'})
    try:
        return list(观测.事件)[观测.继承事件数:]
    finally:
        观测.关闭()


def 有使用记录(自有事件:list)->bool:
    '第一条是继承切断标记时从第二条看起；没有标记时整段都算自写'
    if len(自有事件)==0:
        return False
    首=自有事件[0]
    待查=自有事件
    if 首.类型=='session/end-seed' and 首.数据.get('inherited') is True:
        待查=自有事件[1:]
    for 事件 in 待查:
        if 是使用事件(事件):
            return True
    return False


def 是侧边会话(上下文:上下文,会话:会话)->bool:
    '子会话自己写下过侧边标记才算侧边会话'
    for 事件 in 会话.events:
        记录=插件记录工具.解析插件记录(事件)
        if 记录 is not None and 记录['type']==侧边标记名:
            return True
    return False


def 断言侧边来源(头:dict,子标识:str):
    '没有父会话、或来源是子智能体的都不是侧边会话'
    if 头.get('parentSession') is None or 头.get('origin')=='subagent':
        raise 侧边会话未找到错误(
            '只有侧边会话能按无用归档：会话“'+str(子标识)+'”不是侧边会话',
            {'sessionId':子标识})


def 归档无用的侧边会话(上下文:上下文,子标识:str)->bool:
    '没有任何使用记录就归档，交回这次到底归档了没有'
    if 子标识 in 上下文.workspaceRegistry.归档会话标识列:
        return False
    在线=上下文.sessions.获取(子标识)
    if 在线 is not None:
        断言侧边来源(在线.header,子标识)
        if not 是侧边会话(上下文,在线):
            raise 侧边会话未找到错误(
                '只有侧边会话能按无用归档：会话“'+str(子标识)+'”没写下侧边标记',
                {'sessionId':子标识})
    else:
        观测=上下文.sessionQuery.observeSession(子标识,{'projectionMode':'none'})
        try:
            断言侧边来源(观测.会话头,子标识)
        finally:
            观测.关闭()
    if 有使用记录(读自有事件(上下文,子标识)):
        return False
    上下文.workspaceRegistry.归档会话(子标识,{'stopActivity':True})
    return True
