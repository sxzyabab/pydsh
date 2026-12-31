'六个会话定义。回合和步骤身份来自引擎的匹配位置'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .事件 import 位置回合步,事件指标
lazy from .压缩 import 压缩事件标识,压缩指标,折叠压缩,新压缩状态
lazy from .折叠 import 调用上限,回退状态,折叠事件,新状态,提问内容,步骤指标,触发发送方
lazy from .折叠文本 import 是代码模式
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['目标名','登记统计定义']

目标名='stats'
提示步=0
结束步=100000


def 节点位置(上下文:dict)->dict:
    '优先用起点匹配的位置，否则用最新匹配'
    起点=上下文.get('start')
    if isinstance(起点,dict) and isinstance(起点.get('location'),dict):
        return 起点['location']
    匹配列=上下文.get('matches') or []
    if len(匹配列)>0 and isinstance(匹配列[-1],dict) and isinstance(匹配列[-1].get('location'),dict):
        return 匹配列[-1]['location']
    return {'kind':'unresolved'}


def 统计节点(上下文:dict,锚点:object,数据:dict)->dict:
    '一份贡献的目标信封'
    return {
        'key':上下文.get('key'),
        'kind':上下文.get('kind'),
        'id':上下文.get('id'),
        'target':目标名,
        'anchorSeq':锚点,
        'location':节点位置(上下文),
        'data':数据,
    }


def 步骤状态(上下文:dict)->dict|None:
    '窗口被截断时，用还留着的匹配重折'
    if 上下文.get('state') is not None:
        return 上下文['state']
    return 回退状态(上下文.get('matches'))


def 登记统计定义(上下文:上下文):
    '登记六个定义。卸下插件时由会话注册表拆掉'
    def 步骤匹配(事件:dict)->dict|None:
        '一步的起点，以及它的流、工具和结束'
        种类=事件.get('type')
        数据=事件.get('data') if isinstance(事件.get('data'),dict) else {}
        if 种类=='step/start':
            return {'id':str(数据.get('turn'))+':'+str(数据.get('step')),'role':'start'}
        if 种类 in ('step/end','assistant/live-chunk','assistant/attempt','assistant/message','llm/retry','tool/call','tool/result'):
            return {'id':str(数据.get('turn'))+':'+str(数据.get('step')),'role':'update'}
        return None

    def 步骤开始(_上下文:dict,匹配:dict,读取器:object=None)->dict:
        'step/start 记下序号和时间'
        事件=匹配.get('event') or {}
        if 事件.get('type')!='step/start':
            raise RuntimeError('stats-step start requires step/start')
        数据=事件.get('data') or {}
        状态=新状态(数据.get('turn'),数据.get('step'))
        状态['startSeq']=事件.get('seq')
        状态['startTime']=事件.get('time')
        return 状态

    def 步骤更新(上下文:dict,匹配:dict)->object:
        '后续事件折进已有状态'
        折后状态=折叠事件(上下文.get('state'),匹配.get('event'))
        if 折后状态 is None:
            return 上下文.get('state')
        return 折后状态

    def 步骤发布(匹配:dict)->str:
        '起点和流式增量不发布。定稿消息才发布'
        种类=(匹配.get('event') or {}).get('type')
        if 种类 in ('step/start','assistant/live-chunk','assistant/attempt'):
            return 'none'
        return 'immediate'

    def 步骤视图(上下文:dict)->dict|None:
        '有状态才贡献这一步的指标'
        状态=步骤状态(上下文)
        if 状态 is None:
            return None
        起点=上下文.get('start') or {}
        锚点序号=状态.get('startSeq')
        if 锚点序号 is None:
            锚点序号=(起点.get('event') or {}).get('seq') or 0
        return 统计节点(上下文,锚点序号,{'kind':'step','metrics':步骤指标(状态)})

    def 提问匹配(事件:dict)->dict|None:
        '每条用户消息单独一条'
        if 事件.get('type')=='user/message':
            return {'id':str(事件.get('seq')),'role':'start'}
        return None

    def 提问开始(_上下文:dict,匹配:dict,读取器:object=None)->dict:
        '按来源记下提问正文和图片'
        事件=匹配.get('event') or {}
        if 事件.get('type')!='user/message':
            raise RuntimeError('stats-prompt start requires user/message')
        数据=事件.get('data') or {}
        定位=位置回合步(匹配.get('location'))
        提问体=提问内容(数据)
        状态=新状态(0 if 定位 is None else 定位.get('turn'),提示步,'prompt')
        状态['prompt']=提问体['text']
        状态['images']=提问体['images']
        状态['trigger']=(数据.get('source') or {}).get('kind')
        状态['triggerSender']=触发发送方(数据)
        return 状态

    def 原样(上下文:dict,匹配:object=None)->object:
        '更新不改状态'
        return 上下文.get('state')

    def 立即(匹配:object=None)->str:
        '马上发布'
        return 'immediate'

    def 提问视图(上下文:dict)->dict|None:
        '位置解得出回合才贡献提问'
        状态=上下文.get('state')
        定位=位置回合步(节点位置(上下文))
        if 状态 is None or 定位 is None:
            return None
        起点=上下文.get('start') or {}
        return 统计节点(上下文,(起点.get('event') or {}).get('seq') or 0,{
            'kind':'prompt',
            'turn':定位.get('turn'),
            'prompt':状态.get('prompt'),
            'images':状态.get('images') or [],
            'source':状态.get('trigger') or 'other',
            'sender':状态.get('triggerSender'),
        })

    def 结束匹配(事件:dict)->dict|None:
        '一轮结束一条'
        if 事件.get('type')=='turn/end':
            数据=事件.get('data') or {}
            return {'id':str(数据.get('turn'))+':'+str(结束步),'role':'start'}
        return None

    def 结束开始(_上下文:dict,匹配:dict,读取器:object=None)->dict:
        '记下结束原因和时间'
        事件=匹配.get('event') or {}
        if 事件.get('type')!='turn/end':
            raise RuntimeError('stats-turn-end start requires turn/end')
        数据=事件.get('data') or {}
        原因=数据.get('reason') or {}
        状态=新状态(数据.get('turn'),结束步,'end')
        状态['ended']=True
        状态['endTime']=事件.get('time')
        状态['closed']=True
        状态['closeKind']=原因.get('kind')
        return 状态

    def 结束视图(上下文:dict)->dict|None:
        '有状态才贡献结束标记'
        状态=上下文.get('state')
        if 状态 is None:
            return None
        起点=上下文.get('start') or {}
        return 统计节点(上下文,(起点.get('event') or {}).get('seq') or 0,{
            'kind':'end',
            'turn':状态.get('turn'),
            'closeKind':状态.get('closeKind'),
            'endTime':状态.get('endTime'),
        })

    def 代码匹配(事件:dict)->dict|None:
        '代码模式根调用的内层派发'
        种类=事件.get('type')
        if 种类 not in ('tool/ptc-dispatch-start','tool/ptc-dispatch'):
            return None
        数据=事件.get('data') or {}
        return {
            'id':'code:'+str(数据.get('rootCallId')),
            'role':'start' if 种类=='tool/ptc-dispatch-start' else 'update',
        }

    def 代码开始(_上下文:dict,匹配:dict,读取器:object=None)->dict:
        '从匹配位置取回合和步骤，再折进起点'
        事件=匹配.get('event') or {}
        if 事件.get('type')!='tool/ptc-dispatch-start':
            raise RuntimeError('stats-code-mode start requires tool/ptc-dispatch-start')
        定位=位置回合步(匹配.get('location'))
        if 定位 is None or 定位.get('step') is None:
            底状态=新状态(0,0)
        else:
            底状态=新状态(定位.get('turn'),定位.get('step'))
        折后状态=折叠事件(底状态,事件)
        if 折后状态 is None:
            return 底状态
        return 折后状态

    def 代码视图(上下文:dict)->dict|None:
        '内层调用并回持有运行器的那一步'
        状态=步骤状态(上下文)
        定位=位置回合步(节点位置(上下文))
        if 状态 is None or 定位 is None or 定位.get('step') is None:
            return None
        调用=[调用项 for 调用项 in 步骤指标(状态).调用表 if not 是代码模式(调用项.名称)]
        起点=上下文.get('start') or {}
        return 统计节点(上下文,(起点.get('event') or {}).get('seq') or 0,{
            'kind':'inner',
            'turn':定位.get('turn'),
            'step':定位.get('step'),
            'calls':调用[:调用上限],
        })

    def 压缩匹配(事件:dict)->dict|None:
        '一次压缩事务一条'
        标识=压缩事件标识(事件)
        if 标识 is None:
            return None
        return {'id':标识,'role':'start' if 事件.get('type')=='compaction/start' else 'update'}

    def 压缩开始(_上下文:dict,匹配:dict,读取器:object=None)->dict:
        'compaction/start 打开状态'
        事件=匹配.get('event') or {}
        if 事件.get('type')!='compaction/start':
            raise RuntimeError('stats-compaction start requires compaction/start')
        return 新压缩状态(事件)

    def 压缩更新(上下文:dict,匹配:dict)->dict:
        '摘要和结束折进同一事务'
        return 折叠压缩(上下文.get('state'),匹配.get('event'))

    def 压缩视图(上下文:dict)->dict|None:
        '有状态才贡献压缩行'
        状态=上下文.get('state')
        if 状态 is None:
            return None
        起点=上下文.get('start') or {}
        位置=起点.get('location') if isinstance(起点.get('location'),dict) else {'kind':'unresolved'}
        return {
            'key':上下文.get('key'),
            'kind':上下文.get('kind'),
            'id':上下文.get('id'),
            'target':目标名,
            'anchorSeq':状态.get('startSeq'),
            'location':位置,
            'data':{'kind':'compaction','metrics':压缩指标(状态)},
        }

    def 事件匹配(事件:dict)->dict|None:
        '表能解释的非步骤事件各开一条'
        if 事件指标(事件,None) is None:
            return None
        return {'id':str(事件.get('type'))+':'+str(事件.get('seq')),'role':'start'}

    def 事件开始(_上下文:dict,匹配:dict,读取器:object=None)->object:
        '用匹配位置填回合和步骤'
        指标=事件指标(匹配.get('event'),匹配.get('location'))
        if 指标 is None:
            raise RuntimeError('stats-event start requires a supported event')
        return 指标

    def 事件视图(上下文:dict)->dict|None:
        '起点和状态都在才贡献事件行'
        状态=上下文.get('state')
        起点=上下文.get('start')
        if 状态 is None or not isinstance(起点,dict):
            return None
        return {
            'key':上下文.get('key'),
            'kind':上下文.get('kind'),
            'id':上下文.get('id'),
            'target':目标名,
            'anchorSeq':(起点.get('event') or {}).get('seq'),
            'location':起点.get('location'),
            'data':{'kind':'event','metrics':状态},
        }

    #按步骤、提问、结束、代码、压缩、事件的顺序登记到 stats
    上下文.uiConversation.events.register({
        'kind':'stats-step',
        'target':目标名,
        'match':步骤匹配,
        'start':步骤开始,
        'update':步骤更新,
        'publication':步骤发布,
        'buildViewNode':步骤视图,
    })
    上下文.uiConversation.events.register({
        'kind':'stats-prompt',
        'target':目标名,
        'match':提问匹配,
        'start':提问开始,
        'update':原样,
        'publication':立即,
        'buildViewNode':提问视图,
    })
    上下文.uiConversation.events.register({
        'kind':'stats-turn-end',
        'target':目标名,
        'match':结束匹配,
        'start':结束开始,
        'update':原样,
        'buildViewNode':结束视图,
    })
    上下文.uiConversation.events.register({
        'kind':'stats-code-mode',
        'target':目标名,
        'match':代码匹配,
        'start':代码开始,
        'update':步骤更新,
        'buildViewNode':代码视图,
    })
    上下文.uiConversation.events.register({
        'kind':'stats-compaction',
        'target':目标名,
        'match':压缩匹配,
        'start':压缩开始,
        'update':压缩更新,
        'publication':立即,
        'buildViewNode':压缩视图,
    })
    上下文.uiConversation.events.register({
        'kind':'stats-event',
        'target':目标名,
        'match':事件匹配,
        'start':事件开始,
        'update':原样,
        'buildViewNode':事件视图,
    })
