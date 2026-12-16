'会话还在跑的时候按经过时间出报告。停用后不再发新请求，进行中的请求在下一块停下'
from ....基础设施.通用工具 import 当前毫秒
from ..异常 import 时间线持久化不可用
from ..策略.周期 import 活动区间


def _设置快照(配置):
    '这一次操作内的设置不再跟着易变配置变'
    结果={
        'intervalMs':配置.间隔毫秒,
        'rollupFactors':配置.汇总因子,
        'language':配置.语言,
        'uiLanguage':配置.界面语言,
        'levelPrompts':配置.层级提示,
        'reportMaxTokens':配置.报告令牌上限,
        'summaryPrompt':配置.摘要提示,
        'maxResponseBytes':配置.响应字节上限,
        'timeoutMs':配置.超时毫秒,
    }
    if 配置.报告推理力度 is not None:
        结果['reportReasoningEffort']=配置.报告推理力度
    return 结果


def _刷盘(入口,上下文,状态于):
    '刷盘失败就停。刷盘成功后如果投影已经前进，跟上水位'
    if not 上下文.sessions.落盘(入口['agent'].session):
        raise 时间线持久化不可用('时间线需要耐久的会话存储')
    状态=状态于(入口)
    if 状态['lastReportEnd']>入口['上次结束']:
        入口['已覆盖']=状态['covered']
        入口['上次结束']=状态['lastReportEnd']


def _基底起点(入口,状态,现在):
    '还没有任何工具、也没出过报告时，从当前轮次或现在起算'
    if 状态['toolCount']==0 and 状态['lastReportEnd']==入口['agent'].session.header['createdAt']:
        if 状态['activity']['open'] is None:
            return 现在
        return 状态['activity']['open']
    return 入口['上次结束']


def _基底到期(入口,现在,周期,状态于):
    '距上次基底报告够久，并且这段里确实有工作'
    状态=状态于(入口)
    起点=_基底起点(入口,状态,现在)
    上次=起点
    for 报告 in 状态['view']['reports']:
        if 报告['level']==0:
            时刻=报告['createdAt'] if 'createdAt' in 报告 else 报告['end']
            if 时刻>上次:
                上次=时刻
    if 现在-上次<周期:
        return False
    活动=状态['activity']
    if 状态['toolCount']>入口['已覆盖'] or 活动['olderWorkMs']>0:
        return True
    if len(活动区间(活动,起点,现在))>0 or 活动['open']==现在:
        return True
    return False


def _基底结束(入口,现在,状态于):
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


def _汇总批(报告表,层级,周期,策略,现在):
    '子报告都到点、并且这段已经够长，才合成上一层'
    已用=set()
    上次结束=None
    for 项 in 报告表:
        if 项['level']==层级 and 项['policy']==策略:
            for 子 in 项['children']:
                已用.add(子)
            时刻=项['end']
            if 'createdAt' in 项 and 项['createdAt']>时刻:
                时刻=项['createdAt']
            if 上次结束 is None or 时刻>上次结束:
                上次结束=时刻
    可用=[]
    for 项 in 报告表:
        if 项['level']!=层级-1 or 项['policy']!=策略 or 项['id'] in 已用:
            continue
        时刻=项['end']
        if 'createdAt' in 项 and 项['createdAt']>时刻:
            时刻=项['createdAt']
        if 时刻<=现在:
            可用.append(项)
    可用.sort(key=_结束键)
    if 上次结束 is None:
        起点=现在 if len(可用)==0 else 可用[0]['start']
    else:
        起点=上次结束
    if 现在-起点<周期:
        return []
    return 可用


def _结束键(报告):
    '子报告按结束时间排'
    return 报告['end']


def _可以(入口,层级,现在):
    '这一层的重试时间还没到就不跑'
    return 现在>=入口['重试'].get(层级,0)


def _有汇总(入口,周期表,策略,现在,状态于):
    '有可以合成、并且不缺模型快照的上一层'
    下标=0
    for 周期 in 周期表:
        if 下标>0 and _可以(入口,下标,现在):
            子项=_汇总批(状态于(入口)['view']['reports'],下标,周期,策略,现在)
            if len(子项)>0 and (
                入口['汇总快照'] is not None or all(项['source']=='no-activity' for 项 in 子项)
            ):
                return True
        下标+=1
    return False


def _记下快照(入口,选项,状态于):
    '主请求的消息前缀留给基底报告。汇总只留路由'
    #请求消息和会话消息对得上的前缀留给基底报告
    消息=入口['agent'].session.派生消息()
    请求消息=选项.get('messages') or []
    前缀=0
    for 下标,消息项 in enumerate(请求消息):
        if 下标>=len(消息) or 消息项 is not 消息[下标]:
            break
        前缀+=1
    #基底快照带完整请求；汇总快照只留提供方、模型和空消息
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


def _汇总路由(入口):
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


def _上一份(状态,起点):
    '基底报告拿更早的一份摘要做对照'
    找到=None
    for 项 in 状态['view']['reports']:
        if 项['level']==0 and 项['end']<=起点:
            找到=项
    if 找到 is None:
        return None
    return 找到['summary']
