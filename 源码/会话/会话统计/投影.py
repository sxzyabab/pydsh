'`sessionStats` 投影单元。openStep 是尚未结束的步骤；pendingCalls 是已派发、尚未收到结果的工具调用时刻'
import math#有限数
from ...模型后端.llm import 助手流首令牌时间#嵌入流首 token

def 用量输出令牌(用量):
    '从 assistant/message usage 读 outputTokens'
    if not isinstance(用量,dict):
        return None
    if 'outputTokens' not in 用量:
        return None
    输出令牌=用量['outputTokens']
    if isinstance(输出令牌,bool):#布尔不是数字
        return None
    if isinstance(输出令牌,(int,float)) and math.isfinite(输出令牌) and 输出令牌>=0:
        return int(输出令牌)
    return None

def 生成统计初值(会话头):
    '折叠初始状态。会话头不参与初值'
    return {'turns':0,'steps':0,'llmMs':0,'toolMs':0,'ttftMs':0,'ttftSteps':0,'decodeMs':0,'decodeTokens':0,'lastTurn':None,'openStep':None,'pendingCalls':{}}

def 应用会话统计(状态,事件):
    '纯折叠 sessionStats'
    类型=事件['type']
    数据=事件['data'] if 'data' in 事件 else {}
    时刻=事件['time'] if 'time' in 事件 else 0

    #步骤开始时打开这一步，记下起始时刻
    if 类型=='step/start':
        return {**状态,'openStep':{'turn':数据['turn'],'step':数据['step'],'startTime':时刻,'firstTokenTime':None}}
    if 类型=='assistant/attempt':
        开放=状态['openStep']
        if 开放 is None or 开放['turn']!=数据['turn'] or 开放['step']!=数据['step']:
            return 状态
        尝试首令牌=助手流首令牌时间(数据['stream'] if 'stream' in 数据 else [])
        if 开放['firstTokenTime'] is not None or 尝试首令牌 is None:
            return 状态
        return {**状态,'openStep':{**开放,'firstTokenTime':尝试首令牌}}

    #助手消息到来时结算模型耗时，并累计首 token 与解码
    if 类型=='assistant/message':
        开放=状态['openStep']
        if 开放 is None or 开放['turn']!=数据['turn'] or 开放['step']!=数据['step']:
            return 状态
        流首=助手流首令牌时间(数据['stream'] if 'stream' in 数据 else [])
        首令牌=开放['firstTokenTime'] if 开放['firstTokenTime'] is not None else 流首
        下一={**状态,'llmMs':状态['llmMs']+max(0,时刻-开放['startTime']),'openStep':None}
        if 首令牌 is not None:
            下一['ttftMs']=下一['ttftMs']+max(0,首令牌-开放['startTime'])
            下一['ttftSteps']=下一['ttftSteps']+1
            用量=数据['usage'] if 'usage' in 数据 else None
            输出=用量输出令牌(用量)
            if 输出 is not None:
                下一['decodeMs']=下一['decodeMs']+max(0,时刻-首令牌)
                下一['decodeTokens']=下一['decodeTokens']+输出
        return 下一

    #工具派发记下时刻，结果回来时结算并摘掉这次调用
    if 类型=='tool/call':
        待处理=dict(状态['pendingCalls'])
        待处理[数据['callId']]=时刻
        return {**状态,'pendingCalls':待处理}
    if 类型=='tool/result':
        消息=数据['message'] if 'message' in 数据 else None
        来源=消息['source'] if isinstance(消息,dict) and 'source' in 消息 else {}
        调用标识=来源['callId'] if 'callId' in 来源 else None
        待处理=状态['pendingCalls']
        if 调用标识 not in 待处理:
            return 状态
        新待处理={键名:字段值 for 键名,字段值 in 待处理.items() if 键名!=调用标识}
        return {**状态,'toolMs':状态['toolMs']+max(0,时刻-待处理[调用标识]),'pendingCalls':新待处理}

    #步骤结束累计回合，回合结束清掉还没回来的调用
    if 类型=='step/end':
        回合=数据['turn'] if 'turn' in 数据 else None
        回合计数=状态['turns'] if 状态['lastTurn']==回合 else 状态['turns']+1
        return {**状态,'turns':回合计数,'steps':状态['steps']+1,'lastTurn':回合,'openStep':None}
    if 类型=='turn/end':
        if len(状态['pendingCalls'])==0:
            return 状态
        return {**状态,'pendingCalls':{}}
    return 状态

def 生成统计视图(状态):
    '公开视图是 totals 子集'
    return {'turns':状态['turns'],'steps':状态['steps'],'llmMs':状态['llmMs'],'toolMs':状态['toolMs'],'ttftMs':状态['ttftMs'],'ttftSteps':状态['ttftSteps'],'decodeMs':状态['decodeMs'],'decodeTokens':状态['decodeTokens']}

会话统计投影定义={
    'key':'sessionStats',
    'stateVersion':1,
    'stateSchema':None,#Python 侧不跑 zod
    'init':生成统计初值,
    'apply':应用会话统计,
    'wire':{'viewSchema':None,'view':生成统计视图},
}
