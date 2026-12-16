'会话修复：中断与分叉时，为打开轮次补出确定性的关闭事件与未完成工具结果'
from dataclasses import dataclass as 数据类
from ....模型后端.llm import 消息标识,调用标识
from ....模型后端.llm import 冻结消息

__all__=['工具未启动','工具结局未知','打开轮次关闭器','中断轮次关闭器','构建分叉种子']

工具未启动='TOOL_NOT_STARTED'
工具结局未知='TOOL_OUTCOME_UNKNOWN'

@数据类(frozen=True)
class 未完成调用:
    '打开步骤里还没有结果的一次工具调用。调用序号缺席表示尚未记为已启动'
    步骤:object
    调用序号:object=None

关闭文案={
    'interrupted':{
        'started':'工具调用在已记录后被中断，但没有耐久记下结果。结局未知。是否重试请按工具语义决定：只读或幂等才可重试；若可能有副作用，先核对外部状态或询问用户。不要盲目重试。',
        'notStarted':'工具调用在 Harness 记为已启动之前被中断。若仍需要则重试。',
    },
    'forked':{
        'started':'本分支继承的历史记录了该工具调用已启动，但不含其结果。父会话可能在分叉点之后完成了它。是否重试请按工具语义决定：只读或幂等才可重试；若可能有副作用，先核对外部状态或询问用户。不要盲目重试。',
        'notStarted':'本分支继承的历史没有该工具调用已启动的记录。父会话可能在分叉点之后执行了它。是否重试请按工具语义决定：只读或幂等才可重试；若可能有副作用，先核对外部状态或询问用户。不要盲目重试。',
    },
}

def 打开轮次关闭器(事件列表,起因):
    '返回关闭打开尾轮次的确定性合成事件。起因 kind 为 interrupted 或 forked'
    # 扫日志，记下还开着的轮次、步骤，以及没有结果的工具调用
    打开轮次=None
    打开步骤=None
    未完成={}
    for 事件 in 事件列表:
        match 事件:
            case {'type':'turn/start','data':{'turn':轮次}}:
                打开轮次=轮次
                打开步骤=None
                未完成.clear()
            case {'type':'turn/end'}:
                打开轮次=None
                打开步骤=None
                未完成.clear()
            case {'type':'step/start','data':{'step':步骤}}:
                打开步骤=步骤
            case {'type':'step/end'}:
                未完成.clear()
                打开步骤=None
            case {'type':'assistant/message','data':{'message':{'content':内容},'step':步骤}}:
                for 块 in 内容:
                    if 块['type']=='tool-call':
                        未完成[块['id']]=未完成调用(步骤)
            case {'type':'tool/call','data':{'callId':调用号}}:
                项=未完成.get(调用号)
                if 项 is not None:
                    未完成[调用号]=未完成调用(项.步骤,事件['seq'])
            case {'type':'tool/result','data':{'message':{'source':{'callId':调用号}}}}:
                未完成.pop(调用号,None)
    # 尾上没有打开的轮次，就不合成关闭事件
    if len(事件列表)==0:
        return []
    最后=事件列表[-1]
    if 打开轮次 is None or 最后 is None:
        return []
    序号=最后['seq']+1
    时间=最后['time']
    关闭列表=[]
    文案=关闭文案[起因['kind']]
    # 每个未完成调用补一条工具结果，再补 step/end 和 turn/end
    for 调用号,项 in 未完成.items():
        步骤=项.步骤
        调用序号=项.调用序号
        已启动=调用序号 is not None
        说明=文案['started'] if 已启动 else 文案['notStarted']
        错误={'name':'ToolOutcomeUnknownError','code':工具结局未知} if 已启动 else {'name':'ToolNotStartedError','code':工具未启动}
        消息=冻结消息({
            'id':消息标识(f'{起因["kind"]}-tool-result-{调用号}-{序号}'),
            'role':'tool',
            'toolCallId':调用标识(调用号),
            'isError':True,
            'source':{'kind':'tool','callId':调用标识(调用号)},
            'content':[{'type':'text','text':说明}],
        })
        事件={
            'type':'tool/result',
            'seq':序号,
            'time':时间,
            'data':{
                'turn':打开轮次,
                'step':步骤,
                'message':消息,
                'error':错误,
            },
            'surfaceOp':'append',
        }
        if 已启动:
            事件['sourceEventSeqs']=[调用序号]
        关闭列表.append(事件)
        序号+=1
    if 打开步骤 is not None:
        关闭列表.append({
            'type':'step/end',
            'seq':序号,
            'time':时间,
            'data':{'turn':打开轮次,'step':打开步骤},
        })
        序号+=1
    关闭列表.append({
        'type':'turn/end',
        'seq':序号,
        'time':时间,
        'data':{'turn':打开轮次,'reason':{'kind':起因['kind']}},
    })
    return 关闭列表

def 中断轮次关闭器(事件列表):
    '崩溃恢复入口：关闭被中断的打开尾轮次'
    return 打开轮次关闭器(事件列表,{'kind':'interrupted'})

def 构建分叉种子(事件列表,边界):
    """复制含端点前缀，标记继承切断，用分叉结局关闭打开尾。
    调用方保证边界是已有连续序号"""
    前缀=list(事件列表[:边界+1])
    前缀.append({
        'type':'session/end-seed',
        'seq':边界+1,
        'time':事件列表[边界]['time'],
        'data':{'inherited':True},
    })
    return 前缀+打开轮次关闭器(前缀,{'kind':'forked'})
