'轨迹工具定义：根调用、根结果与 PTC 子分派的调用树'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..异常 import 轨迹错误
lazy from ..支撑.轨迹节点 import 工具块,工具贡献,调用树,轨迹信封
lazy from .助手状态 import 边界判定
lazy from ....工具.值 import 部分参数#流式参数视图
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['工具定义']


class 工具定义:
    '轨迹工具生命周期：根调用、根结果与 PTC 子分派'
    @staticmethod
    def 位置回合(匹配:dict)->object:
        '步或回合位置上的回合号'
        位置=匹配.get('location') or {}
        if 位置.get('kind') in ('step','turn') and isinstance(位置.get('turn'),dict):
            return 位置['turn'].get('turn') or 0
        return 0

    @staticmethod
    def 位置步号(匹配:dict)->object:
        '步位置上的步号'
        位置=匹配.get('location') or {}
        if 位置.get('kind')=='step' and isinstance(位置.get('step'),dict):
            return 位置['step'].get('step') or 0
        return 0

    @staticmethod
    def 匹配(事件:dict)->dict|None:
        '根调用、根结果，以及挂到 rootCallId 的分派'
        类型=事件.get('type')
        数据=事件.get('data') or {}
        if 类型=='tool/call':
            return {'id':str(数据.get('callId')),'role':'start'}
        if 类型=='tool/result':
            来源=(数据.get('message') or {}).get('source') or {}
            return {'id':str(来源.get('callId')),'role':'update'}
        if 类型 in ('tool/ptc-dispatch-start','tool/ptc-dispatch'):
            根=数据.get('rootCallId')
            if isinstance(根,str) and 根!='':
                return {'id':根,'role':'update'}
        return None

    @staticmethod
    def 开始(_上下文:dict,匹配:dict,_读取器:object=None)->调用树:
        '根必须是工具调用'
        事件=匹配['event']
        if 事件.get('type')!='tool/call':
            raise 轨迹错误('轨迹工具调用只能由 tool/call 触发')
        数据=事件.get('data') or {}
        根=工具块(
            调用标识=str(数据.get('callId')),名称=数据.get('name'),
            参数原文=数据.get('arguments'),参数=部分参数.从文本(数据.get('arguments')),
            回合=数据.get('turn'),步号=数据.get('step'),时刻=事件.get('time'),
        )
        return 调用树.从根(根)

    @staticmethod
    def 更新(上下文:dict,匹配:dict)->调用树:
        '根结果替换根块；分派走子树'
        状态=上下文.get('state')
        事件=匹配['event']
        if 事件.get('type')!='tool/result':
            if 状态 is None:
                状态=调用树()
            return 状态.更新分派(匹配,工具定义.位置回合(匹配),工具定义.位置步号(匹配))
        先前=None if 状态 is None else 状态.运行根()
        数据=事件.get('data') or {}
        消息=数据.get('message') or {}
        来源=消息.get('source') or {}
        内容=tuple(消息.get('content') or ())
        元=data.get('meta')
        出错=消息.get('isError') is True
        错误=data.get('error')
        if 先前 is None:
            结果=工具块(
                调用标识=str(来源.get('callId')),已结算=True,
                序号=事件.get('seq'),时刻=事件.get('time'),
                内容=内容,元=元,出错=出错,错误=错误,
            )
        else:
            结果=先前.换结果(
                序号=事件.get('seq'),时刻=事件.get('time'),
                内容=内容,元=元,出错=出错,错误=错误,
            )
        if 状态 is None:
            状态=调用树()
        return 状态.换根(结果)

    @staticmethod
    def 回放状态(上下文:dict)->调用树|None:
        '没有状态时，从结果匹配回放分派再投影'
        结果匹配=None
        for 匹配 in 上下文.get('matches') or []:
            if (匹配.get('event') or {}).get('type')=='tool/result':
                结果匹配=匹配
                break
        if 结果匹配 is None:
            return None
        事件=结果匹配['event']
        数据=事件.get('data') or {}
        消息=数据.get('message') or {}
        来源=消息.get('source') or {}
        根=工具块(
            调用标识=str(来源.get('callId')),已结算=True,
            序号=事件.get('seq'),时刻=事件.get('time'),
            内容=tuple(消息.get('content') or ()),元=data.get('meta'),
            出错=消息.get('isError') is True,错误=data.get('error'),
        )
        状态=调用树.从根(根)
        for 匹配 in 上下文.get('matches') or []:
            状态=状态.更新分派(匹配,工具定义.位置回合(匹配),工具定义.位置步号(匹配))
        return 状态

    @staticmethod
    def 视图(上下文:dict)->dict|None:
        '投影根调用。没有状态时从结果匹配回放分派'
        状态=上下文.get('state')
        if 状态 is None:
            状态=工具定义.回放状态(上下文)
            if 状态 is None:
                return None
        打断=边界判定.找(上下文)
        根=状态.投影根(打断)
        if 根 is None:
            return None
        锚点=(上下文.get('start') or {}).get('event',{}).get('seq')
        if 锚点 is None:
            锚点=根.序号 if 根.已结算 else ((上下文.get('matches') or [{}])[0].get('event') or {}).get('seq') or 0
        return 轨迹信封.构造(上下文,锚点,工具贡献(根=根))

    @staticmethod
    def 登记(上下文:上下文):
        '登记轨迹工具生命周期，含嵌套 PTC 分派'
        上下文.uiConversation.events.register({
            'kind':'trajectory-tool-call',
            'target':'trajectory',
            'match':工具定义.匹配,
            'start':工具定义.开始,
            'update':工具定义.更新,
            'buildViewNode':工具定义.视图,
        })
