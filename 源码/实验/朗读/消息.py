'按窗口从已存会话日志里读一条助手消息'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...会话.会话持久化 import 会话持久化未找到错误

from dataclasses import dataclass as 数据类

__all__=['读取回复','读取指定回复','窗口事件数','回复记录']
if 仅类型检查:
    from ...依赖.cordis import 上下文


@数据类(frozen=True)
class 回复记录:
    '一条助手消息的序号与 Markdown'
    序号:int
    正文:str

窗口事件数=256#每次存储调用读这么多事件


def _回复在(事件表:list,消息标识:str)->回复记录|None:
    '在这一批事件里找那条助手消息'
    for 事件 in 事件表:
        if 事件['type']!='assistant/message':
            continue
        消息=事件['data']['message']
        if 消息['id']!=消息标识:
            continue
        片段=[]
        for 块 in 消息['content']:
            if 块['type']=='text':
                片段.append(块['text'])
        return 回复记录(事件['seq'],''.join(片段))
    return None


def _找回复(句柄:object,消息标识:str,日志长度:int|None)->回复记录|None:
    '从最新一窗往回找。回复通常在末尾，往回找的命中更快'
    if 日志长度 is not None:
        停止位=日志长度
        while 停止位>0:
            起点=max(0,停止位-窗口事件数)
            事件表=句柄.读取事件切片(起点,停止位-起点)['events']
            找到=_回复在(事件表,消息标识)
            if 找到 is not None:
                return 找到
            停止位=停止位-窗口事件数
        return None
    起点=0
    while True:
        事件表=句柄.读取事件切片(起点,窗口事件数)['events']
        找到=_回复在(事件表,消息标识)
        if 找到 is not None or len(事件表)<窗口事件数:
            return 找到
        起点=起点+窗口事件数


def 读取回复(上下文:上下文,会话标识:str,消息标识:str)->回复记录|None:
    '''读一条助手消息。活会话先落盘，因为最新的几条可能还没进存储。

    存储里根本没有这份会话时交出 None，调用方据此报消息不存在
    '''
    会话=上下文.sessions.获取(会话标识)
    try:
        if 会话 is not None:
            上下文.sessions.落盘(会话)
            日志长度=会话.seq
        句柄=上下文.sessionPersistence.打开(会话标识,'read')
        with 句柄:
            return _找回复(句柄,消息标识,日志长度)
    except 会话持久化未找到错误:
        return None


def 读取指定回复(上下文:上下文,会话标识:str,消息标识:str,序号:int)->回复记录|None:
    '读计划里记下的那一条事件，并核对它确实是这条消息'
    try:
        句柄=上下文.sessionPersistence.打开(会话标识,'read')
    except 会话持久化未找到错误:
        return None
    with 句柄:
        return _回复在(句柄.读取事件切片(序号,1)['events'],消息标识)
