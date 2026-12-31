'轨迹助手定义：步开始、流式、定稿、尝试、重试与步结束，以及回合结束'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..异常 import 轨迹错误
lazy from ..支撑.轨迹节点 import 助手节点,助手流式,助手贡献,回合结束贡献,轨迹信封
lazy from ..支撑.轨迹记录 import 助手指标,轨迹用量,请求记录,运行态
lazy from .助手状态 import 助手状态,边界判定
lazy from .轨迹表投影 import 轨迹投影工具
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['助手定义']


class 助手事实:
    '一步助手的中间状态到贡献的换算：定稿节点、流式块与请求三样'
    @staticmethod
    def 定稿节点(状态:助手状态)->助手节点|None:
        '定稿消息收成助手节点；没有定稿就按闭合边界收成打断'
        定稿匹配=状态.定稿 or {}
        定稿事件=定稿匹配.get('event') or {}
        if 定稿事件.get('type')=='assistant/message':
            数据=定稿事件.get('data') or {}
            消息=数据.get('message') or {}
            来源=消息.get('source') or {}
            计时=助手指标(
                记录计时=True,
                步开始时间=状态.起始时间 if 状态.已开始 else None,
                首令牌时间=状态.首令牌时间,
                完成时间=定稿事件.get('time'),
            )
            return 助手节点(
                序号=定稿事件.get('seq'),时刻=定稿事件.get('time'),
                回合=状态.回合,步号=状态.步号,消息标识=消息.get('id'),
                块列=轨迹投影工具.转助手块列表(消息.get('content') or ()),
                用量=轨迹用量.从提供方(数据.get('usage')),
                提供方=来源.get('provider'),模型=来源.get('model'),
                计时=计时,打断=数据.get('interrupted') is True,
            )

        #否则有可见块且步已关，记成打断
        边界=边界判定.找({'state':状态,'start':None,'matches':None})
        if not isinstance(边界,dict) or not 状态.有可见块():
            return None
        计时=助手指标(
            记录计时=True,
            步开始时间=状态.起始时间 if 状态.已开始 else None,
            首令牌时间=状态.首令牌时间,
            完成时间=边界.get('time'),
        )
        return 助手节点(
            序号=(边界.get('seq') or 0)-0.9,时刻=边界.get('time'),
            回合=状态.回合,步号=状态.步号,
            块列=状态.压缩块列(),计时=计时,打断=True,
        )

    @staticmethod
    def 流式块(状态:助手状态,边界:dict|None)->助手流式|None:
        '还没定稿且步没关时留下流式块'
        if 边界 is not None or not 状态.已开始:
            return None
        块列=状态.压缩块列()
        if len(块列)==0:
            return None
        计时=助手指标(
            记录计时=True,
            步开始时间=状态.起始时间,
            首令牌时间=状态.首令牌时间,
        )
        return 助手流式(回合=状态.回合,步号=状态.步号,块列=块列,计时=计时)

    @staticmethod
    def 请求(状态:助手状态,节点:助手节点|None,边界:dict|None)->请求记录|None:
        '步已开始才附一条请求'
        if not 状态.已开始:
            return None
        if 节点 is not None:
            状态名=运行态.错误 if 节点.打断 else 运行态.完成
        elif 边界 is not None:
            状态名=运行态.错误
        else:
            状态名=运行态.等待
        完成于=None if 节点 is None else 节点.时刻
        if 完成于 is None and isinstance(边界,dict):
            完成于=边界.get('time')
        重试=状态.重试
        return 请求记录(
            用途='assistant',起始序号=状态.起始序号,回合=状态.回合,步号=状态.步号,
            开始于=状态.起始时间,完成于=完成于,状态=状态名,
            错误=None if 重试 is None else 重试.消息,
            错误码=None if 重试 is None else 重试.码,
            结果序号=None if 节点 is None else 节点.序号,
            提供方=None if 节点 is None else 节点.提供方,
            模型=None if 节点 is None else 节点.模型,
            用量=状态.用量,重试=None if 重试 is None else 重试.次数,
            最大重试=None if 重试 is None else 重试.上限,
            重试延迟毫秒=None if 重试 is None else 重试.延迟毫秒,
        )


class 助手定义:
    '轨迹助手生命周期：步开始、流式、定稿、尝试、重试与步结束，以及回合结束'
    @staticmethod
    def 匹配(事件:dict)->dict|None:
        '步开始、助手流、定稿、尝试、重试和步结束归到同一步'
        类型=事件.get('type')
        数据=事件.get('data') or {}
        if 类型=='step/start':
            return {'id':str(数据.get('turn'))+':'+str(数据.get('step')),'role':'start'}
        if 类型 in ('assistant/live-chunk','assistant/message','assistant/attempt','llm/retry','step/end'):
            return {'id':str(数据.get('turn'))+':'+str(数据.get('step')),'role':'update'}
        return None

    @staticmethod
    def 开始(_上下文:dict,匹配:dict,_读取器:object=None)->助手状态:
        '步开始记下回合、步和起始时间'
        if 匹配['event'].get('type')!='step/start':
            raise 轨迹错误('轨迹助手的步开始只能由 step/start 触发')
        数据=匹配['event'].get('data') or {}
        return 助手状态.起始(
            数据.get('turn'),数据.get('step'),匹配['event'].get('seq'),
            匹配['event'].get('time'),True,
        )

    @staticmethod
    def 更新(上下文:dict,匹配:dict)->助手状态:
        '流式块、定稿、尝试、步结束和重试'
        状态=上下文.get('state')
        if 状态 is None:
            状态=助手状态()
        事件=匹配['event']
        类型=事件.get('type')
        if 类型=='assistant/live-chunk':
            数据=事件.get('data') or {}
            return 状态.更新块(数据.get('chunk') or {},事件.get('seq'),事件.get('time'))
        if 类型=='assistant/message':
            return 状态.结算消息(匹配,事件)
        if 类型=='assistant/attempt':
            return 状态.结算计时(事件)
        if 类型=='step/end':
            return 状态.带步结束(匹配)
        if 类型!='llm/retry':
            return 状态
        数据=事件.get('data') or {}
        return 状态.记重试(轨迹投影工具.展示失败(数据.get('failure')),数据)

    @staticmethod
    def 发布(匹配:dict)->str:
        '步开始和尝试不发布；用量与结束块也不发布'
        类型=匹配['event'].get('type')
        if 类型 in ('step/start','assistant/attempt'):
            return 'none'
        if 类型!='assistant/live-chunk':
            return 'immediate'
        块类型=((匹配['event'].get('data') or {}).get('chunk') or {}).get('type')
        if 块类型 in ('usage','finish'):
            return 'none'
        return 'animation-frame'

    @staticmethod
    def 读状态(上下文:dict)->助手状态|None:
        '没有现成状态就按匹配回放'
        状态=上下文.get('state')
        if 状态 is not None:
            return 状态
        状态=助手状态()
        for 匹配 in 上下文.get('matches') or []:
            状态=状态.回放(匹配)
        if 状态.已开始:
            return 状态
        return None

    @staticmethod
    def 视图(上下文:dict)->dict|None:
        '定稿、打断或仍在流的助手贡献'
        状态=助手定义.读状态(上下文)
        if 状态 is None:
            return None
        节点=助手事实.定稿节点(状态)
        边界=边界判定.找(上下文)
        流式=None if 节点 is not None else 助手事实.流式块(状态,边界)
        请求=助手事实.请求(状态,节点,边界)
        if 节点 is None and 流式 is None and 请求 is None:
            return None
        贡献=助手贡献(节点=节点,流式=流式,请求=请求)
        return 轨迹信封.构造(上下文,状态.起始序号,贡献)

    @staticmethod
    def 回合结束匹配(事件:dict)->dict|None:
        '回合结束各开一条'
        if 事件.get('type')=='turn/end':
            return {'id':str(事件.get('seq')),'role':'start'}
        return None

    @staticmethod
    def 回合结束开始(_上下文:dict,匹配:dict,_读取器:object=None)->回合结束贡献:
        '错误原因收成可展示的失败字段'
        if 匹配['event'].get('type')!='turn/end':
            raise 轨迹错误('轨迹回合结束只能由 turn/end 触发')
        数据=匹配['event'].get('data') or {}
        原因=数据.get('reason') or {}
        失败=轨迹投影工具.展示失败(原因.get('error')) if 原因.get('kind')=='error' else None
        return 回合结束贡献(
            回合=数据.get('turn'),序号=匹配['event'].get('seq'),时刻=匹配['event'].get('time'),
            错误=None if not isinstance(失败,dict) else 失败.get('message'),
            错误码=None if not isinstance(失败,dict) else 失败.get('code'),
        )

    @staticmethod
    def 回合结束更新(上下文:dict,_匹配:object=None)->object:
        '更新不改状态'
        return 上下文.get('state')

    @staticmethod
    def 回合结束视图(上下文:dict)->dict|None:
        '有状态才贡献回合结束'
        状态=上下文.get('state')
        if 状态 is None:
            return None
        return 轨迹信封.构造(上下文,状态.序号,状态)

    @staticmethod
    def 登记(上下文:上下文):
        '登记轨迹助手生命周期和回合结束'
        上下文.uiConversation.events.register({
            'kind':'trajectory-assistant-step',
            'target':'trajectory',
            'match':助手定义.匹配,
            'start':助手定义.开始,
            'update':助手定义.更新,
            'publication':助手定义.发布,
            'buildViewNode':助手定义.视图,
        })
        上下文.uiConversation.events.register({
            'kind':'trajectory-turn-end',
            'target':'trajectory',
            'match':助手定义.回合结束匹配,
            'start':助手定义.回合结束开始,
            'update':助手定义.回合结束更新,
            'buildViewNode':助手定义.回合结束视图,
        })
