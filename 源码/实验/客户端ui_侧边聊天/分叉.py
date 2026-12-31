'从来源会话的最后一个已存事件切出一场侧边会话：继承前缀，清掉继承下来的任务、目标与计划模式'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from uuid import uuid4 as 随机标识
lazy from ...基础设施.通用工具 import 当前毫秒
lazy from ...内核.会话 import 轮次修复工具
lazy from .异常 import (
    侧边会话不可分叉错误,侧边会话未找到错误,
    侧边会话来源不允许错误,侧边会话挂接失败错误,
)
lazy from .投影 import 记下侧边自身,读取侧边来源
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...会话检索.会话查询 import 会话观测

__all__=['默认标题前缀','分叉侧边会话']

默认标题前缀='侧边对话'


def 最后边界(事件列表:list)->int|None:
    '最后一个已存事件的序号，前提是日志里已经出现过 turn/start'
    有开始=False
    最后=None
    for 事件 in 事件列表:
        if 事件.类型=='turn/start':
            有开始=True
        最后=事件.序号
    return 最后 if 有开始 else None


def 已记子会话(上下文:上下文,观测:会话观测)->set:
    '来源记过或还在线的侧边会话标识。初始标题按它的条数编号'
    已记=set()
    投影=观测.投影
    if isinstance(投影,dict) and isinstance(投影.get('values'),dict):
        已记=set(投影['values'].get('sideConversations') or [])
    归档=set(上下文.workspaceRegistry.归档会话标识列)
    for 会话 in 上下文.sessions.列出():
        头=会话.header
        if 头.get('parentSession')!=观测.会话头['id'] or 头.get('origin')=='subagent':
            continue
        if 会话.id in 归档:
            continue
        已记.add(会话.id)
    return 已记


def 初始标题(上下文:上下文,观测:会话观测,前缀:str)->str:
    '同一来源的侧边会话按已有场数编号，第一场用裸前缀'
    已记=已记子会话(上下文,观测)
    return 前缀 if len(已记)==0 else 前缀+' ('+str(len(已记))+')'


def 分叉工作区(上下文:上下文,观测:会话观测)->object|None:
    '来源直接挂着的那个工作区；没挂就沿父链找最近的祖先所属工作区'
    列表=上下文.workspaceRegistry.列出()
    for 工作区 in 列表:
        if 观测.会话头['id'] in 工作区.会话标识列:
            return 工作区
    if 观测.会话头.get('parentSession') is None:
        return None
    谱系=上下文.sessionQuery.追踪会话谱系(观测.会话头['id'])
    for 祖先 in 谱系.祖先:
        祖头=祖先.会话头
        for 工作区 in 列表:
            if 祖头['id'] in 工作区.会话标识列:
                return 工作区
    return None


def 来源预设(上下文:上下文,观测:会话观测)->tuple:
    '来源用的预设服务与解析后的预设标识，两者都可能为 None'
    服务=上下文.获取服务('agentPresets')
    if 服务 is None:
        return None,None
    投影=观测.投影
    标识=None
    if isinstance(投影,dict) and isinstance(投影.get('values'),dict):
        标识=投影['values'].get('agentPreset')
    return 服务,服务.解析(标识).标识


def 清继承状态(上下文:上下文,智能体:object):
    '继承前缀带过来的待办、目标与计划模式在子会话里一律清掉'
    会话=智能体.session
    状态表=上下文.sessionProjections
    待办=状态表.状态(会话,'todos')
    if isinstance(待办,list) and len(待办)>0:
        会话.追加('todo/write',{'todos':[]})
    计划=状态表.状态(会话,'plan')
    if isinstance(计划,dict) and (计划.get('active') is True or 计划.get('pending') is True):
        会话.追加('plan/mode',{'active':False})
    当前=状态表.状态(会话,'goal')#主机状态：current.goal 才是目标快照
    目标=None if not isinstance(当前,dict) else 当前.get('current')
    快照=None if not isinstance(目标,dict) else 目标.get('goal')
    if isinstance(快照,dict):
        会话.追加('goal/change',{
            'kind':'goal/change',
            'version':1,
            'operation':'clear',
            'cleared':{'id':快照['id'],'revision':快照['revision']+1},
            'clearedAt':max(当前毫秒(),目标['updatedAt']),
        })


def 分叉侧边会话(上下文:上下文,来源标识:str,标题前缀:str)->str:
    '切前缀、建子会话、挂工作区，交回新会话标识'
    try:
        观测=上下文.sessionQuery.observeSession(来源标识)
    except Exception as 错误:
        raise 侧边会话未找到错误(
            '会话“'+str(来源标识)+'”读不到：'+str(错误),{'sessionId':来源标识})
    try:
        头=观测.会话头
        if 头.get('origin')=='subagent':
            raise 侧边会话来源不允许错误('子智能体会话不能作为侧边会话的来源')
        源会话=上下文.sessions.获取(来源标识)
        if 源会话 is not None and 读取侧边来源(上下文.sessionProjections,源会话) is not None:
            raise 侧边会话来源不允许错误('侧边会话不能再开侧边会话')
        事件列表=list(观测.事件)
        边界=最后边界(事件列表)
        if 边界 is None:
            raise 侧边会话不可分叉错误(
                '会话“'+str(来源标识)+'”还没有已开始的回合，切不出可继承的前缀',
                详情={'sessionId':来源标识})
        种子=轮次修复工具.构建分叉种子(事件列表,边界)
        工作区=分叉工作区(上下文,观测)
        预设服务,预设标识=来源预设(上下文,观测)
        标题=初始标题(上下文,观测,标题前缀)
        子标识='session-'+随机标识().hex
        选择=上下文.agentDefaultModel.当前选择()
        元={'isSeeded':True,'parentSession':来源标识}
        if 头.get('cwd') is not None:
            元['cwd']=头['cwd']
        if 预设标识 is not None:
            元['agentPreset']=预设标识

        def 设置(子上下文:上下文,智能体:object):
            '未发布窗口：清收件箱、写侧边标记与初始标题，挂预设，再清继承状态'
            智能体.inbox.清空()
            记下侧边自身(智能体.session,来源标识)
            智能体.session.追加('session/title',{
                'title':标题,'messageSeqs':[],'source':{'kind':'user'},
            })
            if 预设服务 is not None and 预设标识 is not None:
                预设服务.挂载(子上下文,预设标识)
            清继承状态(子上下文,智能体)

        上下文.agents.创建({
            'sessionId':子标识,
            'seed':种子,
            'inheritedEventCount':边界+1,
            'meta':元,
            'agentOptions':{'provider':选择.提供方,'model':选择.模型},
            'setup':设置,
        })
    finally:
        观测.关闭()
    if 工作区 is not None:
        try:
            工作区.挂接会话(子标识)
        except Exception as 错误:
            raise 侧边会话挂接失败错误(子标识,工作区.标识,错误)
    return 子标识
