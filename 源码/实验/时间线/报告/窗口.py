'会话还在跑的时候按经过时间出报告。停用后不再发新请求，进行中的请求在下一块停下'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类
from ....基础设施.通用工具 import 当前毫秒
from ..异常 import 时间线持久化不可用
from ..策略.周期 import 周期工具,报告节奏
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ..策略.配置 import 实时配置
    from ..记录.校验报告 import 时间线报告

__all__=['报告设置','报告窗口工具']


@数据类(frozen=True)
class 报告设置:
    '一次报告操作锁住的配置快照，生成与摘要共用'
    节奏: 报告节奏
    语言: str
    界面语言: str
    层级提示: tuple
    报告令牌上限: int
    摘要提示: str
    响应字节上限: int
    超时毫秒: int
    报告推理力度: object=None

    @staticmethod
    def 从配置(配置:实时配置)->报告设置:
        '从实时配置拍一份本次操作不再变化的设置'
        力度=配置.报告推理力度
        return 报告设置(
            报告节奏(配置.间隔毫秒,tuple(配置.汇总因子)),
            配置.语言,
            配置.界面语言,
            tuple(配置.层级提示),
            配置.报告令牌上限,
            配置.摘要提示,
            配置.响应字节上限,
            配置.超时毫秒,
            力度,
        )

    def 层级说明(自身,层级:int)->str:
        '这一层额外的报告要求，没写就是空串'
        if 层级<len(自身.层级提示):
            return 自身.层级提示[层级].strip()
        return ''


class 报告窗口工具:
    '报告调度窗口、基底与汇总批的判断和请求快照'
    @staticmethod
    def 刷盘(入口:dict,上下文:上下文,状态于:可调用):
        '刷盘失败就停。刷盘成功后如果投影已经前进，跟上水位'
        if not 上下文.sessions.落盘(入口['agent'].session):
            raise 时间线持久化不可用('时间线需要耐久的会话存储')
        状态=状态于(入口)
        if 状态['lastReportEnd']>入口['上次结束']:
            入口['已覆盖']=状态['covered']
            入口['上次结束']=状态['lastReportEnd']

    @staticmethod
    def 基底起点(入口:dict,状态:dict,现在:int)->int|float:
        '还没有任何工具、也没出过报告时，从当前轮次或现在起算'
        if 状态['toolCount']==0 and 状态['lastReportEnd']==入口['agent'].session.header['createdAt']:
            if 状态['activity']['open'] is None:
                return 现在
            return 状态['activity']['open']
        return 入口['上次结束']

    @staticmethod
    def 基底到期(入口:dict,现在:int,周期:object,状态于:可调用)->bool:
        '距上次基底报告够久，并且这段里确实有工作'
        状态=状态于(入口)
        起点=报告窗口工具.基底起点(入口,状态,现在)
        上次=起点
        for 报告 in 状态['view']['reports']:
            if 报告.层级==0:
                时刻=报告.终点 if 报告.创建时刻 is None else 报告.创建时刻
                if 时刻>上次:
                    上次=时刻
        if 现在-上次<周期:
            return False
        活动=状态['activity']
        if 状态['toolCount']>入口['已覆盖'] or 活动['olderWorkMs']>0:
            return True
        if len(周期工具.活动区间(活动,起点,现在))>0 or 活动['open']==现在:
            return True
        return False

    @staticmethod
    def 基底结束(入口:dict,现在:int,状态于:可调用)->int|None:
        '只覆盖最后一次完整请求。后面的工具批次留到下一次'
        计数=状态于(入口)['toolCount']
        if 计数==入口['已覆盖']:
            return 现在
        快照=入口['快照']
        if 快照 is None or 快照['toolCount']<=入口['已覆盖']:
            return None
        if 快照['toolCount']==计数:
            if 入口['快照当前']:
                return 现在
            return None
        if 快照['time']>入口['上次结束'] and 快照['time']<=现在:
            return 快照['time']
        return None

    @staticmethod
    def 汇总批(报告表:list,层级:int,周期:object,策略:str,现在:int)->list:
        '子报告都到点、并且这段已经够长，才合成上一层'
        已用=set()
        上次结束=None
        for 项 in 报告表:
            if 项.层级==层级 and 项.策略==策略:
                for 子 in 项.子项:
                    已用.add(子)
                时刻=项.终点
                if 项.创建时刻 is not None and 项.创建时刻>时刻:
                    时刻=项.创建时刻
                if 上次结束 is None or 时刻>上次结束:
                    上次结束=时刻
        可用=[]
        for 项 in 报告表:
            if 项.层级!=层级-1 or 项.策略!=策略 or 项.标识 in 已用:
                continue
            时刻=项.终点
            if 项.创建时刻 is not None and 项.创建时刻>时刻:
                时刻=项.创建时刻
            if 时刻<=现在:
                可用.append(项)
        可用.sort(key=报告窗口工具.获取结束键)
        if 上次结束 is None:
            起点=现在 if len(可用)==0 else 可用[0].起点
        else:
            起点=上次结束
        if 现在-起点<周期:
            return []
        return 可用

    @staticmethod
    def 获取结束键(报告:时间线报告)->object:
        '子报告按结束时间排'
        return 报告.终点

    @staticmethod
    def 可以(入口:dict,层级:int,现在:int)->bool:
        '这一层的重试时间还没到就不跑'
        return 现在>=入口['重试'].get(层级,0)

    @staticmethod
    def 有汇总(入口:dict,周期表:tuple,策略:str,现在:int,状态于:可调用)->bool:
        '有可以合成、并且不缺模型快照的上一层'
        下标=0
        for 周期 in 周期表:
            if 下标>0 and 报告窗口工具.可以(入口,下标,现在):
                子项=报告窗口工具.汇总批(状态于(入口)['view']['reports'],下标,周期,策略,现在)
                if len(子项)>0 and (
                    入口['汇总快照'] is not None or all(项.来源=='no-activity' for 项 in 子项)
                ):
                    return True
            下标+=1
        return False

    @staticmethod
    def 记下快照(入口:dict,选项:dict,状态于:可调用):
        '主请求的消息前缀留给基底报告。汇总只留路由'
        消息=入口['agent'].session.派生消息()
        请求消息=选项.get('messages') or []
        前缀=0
        for 下标,消息项 in enumerate(请求消息):
            if 下标>=len(消息) or 消息项 is not 消息[下标]:
                break
            前缀+=1
        请求=dict(选项)
        请求.pop('signal',None)
        入口['快照']={
            'request':请求,
            'prefixLength':前缀,
            'toolCount':状态于(入口)['toolCount'],
            'seq':max(0,入口['agent'].session.seq-1),
            'time':当前毫秒(),
        }
        入口['快照当前']=True
        入口['汇总快照']={
            'request':{
                'provider':请求.get('provider'),
                'model':请求.get('model'),
                'sessionId':选项.get('sessionId'),
                'messages':[],
            },
            'prefixLength':0,
            'toolCount':入口['快照']['toolCount'],
            'seq':入口['快照']['seq'],
            'time':入口['快照']['time'],
        }

    @staticmethod
    def 汇总路由(入口:dict)->dict|None:
        '汇总优先用当前模型。没有就用上一次主请求的路由'
        已有=入口['快照'] if 入口['快照'] is not None else 入口['汇总快照']
        选择=入口['agent'].options
        if 已有 is None or 'provider' not in 选择 or 'model' not in 选择:
            return 已有
        return {
            'request':{
                'provider':选择['provider'],
                'model':选择['model'],
                'sessionId':入口['agent'].session.id,
                'messages':[],
            },
            'prefixLength':0,
            'toolCount':已有['toolCount'],
            'seq':已有['seq'],
            'time':已有['time'],
        }

    @staticmethod
    def 获取上一份(状态:dict,起点:object)->dict|None:
        '基底报告拿更早的一份摘要做对照'
        找到=None
        for 项 in 状态['view']['reports']:
            if 项.层级==0 and 项.终点<=起点:
                找到=项
        if 找到 is None:
            return None
        return 找到.摘要.转字典()
