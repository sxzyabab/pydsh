'工作区归档准入：仍在回合内的子智能体后代及其随会话归档的停止方式'
from __future__ import annotations
lazy from collections import deque#按发现顺序走后代，避免列表头弹出
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .描述符 import 子智能体描述符工具
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['安装子智能体归档准入']

def 安装子智能体归档准入(上下文:上下文):
    '回答 workspace/session-activity'

    def 会话活动(载荷:dict,下一步:可调用,*其余:object)->object:
        '把仍在运行的子智能体后代并入活动列表'
        _=其余
        会话标识=载荷['sessionId']
        运行中=运行中后代(上下文,会话标识)
        其余活动=下一步()
        if len(运行中)==0:
            return 其余活动
        自有={'kind':'subagent','items':[描述(上下文,孩子) for 孩子 in 运行中]}
        return [自有]+list(其余活动)

    上下文.监听('workspace/session-activity',会话活动)

def 运行中后代(上下文:上下文,根标识:str)->list:
    '按耐久血统收集仍在回合内的子智能体后代'
    孩子表={}
    for 智能体 in 上下文.agents.列出():
        头=智能体.session.header
        父会话=头['parentSession'] if 'parentSession' in 头 else None
        来源=头['origin'] if 'origin' in 头 else None
        if 父会话 is None or 来源!='subagent':
            continue
        同级=孩子表.get(父会话)
        if 同级 is None:
            同级=[]
            孩子表[父会话]=同级
        同级.append(智能体)
    运行中=[]
    待定=deque([根标识])
    访过的标识=set()
    while len(待定)>0:
        父标识=待定.popleft()
        if 父标识 in 访过的标识:
            continue
        访过的标识.add(父标识)
        for 孩子 in 孩子表.get(父标识) or []:
            if 孩子.状态=='running':
                运行中.append(孩子)
            待定.append(孩子.id)
    return 运行中

def 描述(上下文:上下文,孩子:object)->dict:
    '活动项：标识，外加描述符上的创建标签'
    查询=上下文.获取服务('sessionQuery',False)
    if 查询 is None:
        return {'id':孩子.id}
    try:
        观察=查询.observeSession(孩子.id,{'projectionMode':'none'})
        事件=观察.事件[观察.继承事件数:]
        描述符=子智能体描述符工具.还原(事件)
        标签=None if 描述符 is None else 描述符.标签
        if 标签 is None:
            return {'id':孩子.id}
        return {'id':孩子.id,'label':标签}
    except Exception:
        return {'id':孩子.id}
