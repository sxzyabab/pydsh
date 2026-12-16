import json#编码父 id 与结构化结果
from ....模型后端.llm import 创建用户消息,截上下文摘要

__all__=[
    '创建智能体消息','附可续运行返回指引','创建结算消息',
]

def 智能体消息来源(发送方):
    '相邻智能体消息的耐久归属'
    return {'kind':'agent-message','form':'relay','senderSessionId':发送方.id}

def 创建智能体消息(发送方,内容):
    '建造一条相邻智能体消息的模型可见与耐久表示'
    return 创建用户消息({
        'content':[{'type':'text','text':'智能体 '+str(发送方.id)+' 发来一条消息：'},*内容],
        'source':智能体消息来源(发送方),
    })

def 附可续运行返回指引(父标识,提示):
    '在可续运行子体的初始任务后追加返回指引'
    编码父=json.dumps(父标识)
    return [*提示,{
        'type':'text',
        'text':(
            '你的父智能体 id 是 '+编码父+'。结束前，用 '
            +'send_message({ agent_id: '+编码父+', message: "<自包含结果>" }) 把结果发给该智能体。父智能体与你'
            +'共享工作区，但不会自动收到你的记录、工具输出或推理。当某项发现会改变父智能体下一步该做什么时，也要更早发送消息；发送消息'
            +'不会结束你的回合。'
        ),
    }]

def 结算摘要(子标识,停止原因,可续运行):
    '用父任务的词汇说明后台子体为何结束'
    主语='后台子智能体 '+str(子标识)
    if 停止原因=='completed':
        if 可续运行:
            return 主语+' 已结束，除非你再给它发消息，否则不会继续工作。'
        return 主语+' 已结束。它不能再接收后续消息。'
    if 停止原因=='aborted':
        return 主语+' 在完成前被停止。'
    if 停止原因=='max-tokens':
        return 主语+' 在完成前用尽了篇幅。'
    if 停止原因=='refusal':
        return 主语+' 拒绝了该任务。'
    if 停止原因=='error':
        return 主语+' 在完成前失败。'
    return 主语+' 在完成前异常结束（'+str(停止原因)+'）。'

def 创建结算消息(子标识,终态,可续运行=True):
    '用子体非空收尾文本建造运行时自己的结算通知'
    摘要=结算摘要(子标识,终态['stopReason'],可续运行)
    收尾文本=[]
    for 输出块 in 终态['output']:
        if isinstance(输出块,dict) and 输出块.get('type')=='text' and isinstance(输出块.get('text'),str) and len(输出块['text'])>0:
            收尾文本.append(输出块)
    内容=[{'type':'text','text':摘要}]
    if len(收尾文本)==0:
        内容.append({'type':'text','text':'它没有留下结束消息。'})
    else:
        内容.append({'type':'text','text':'它的结束消息：'})
        内容.extend(收尾文本)
    if 'structured' in 终态 and 终态['structured'] is not None:
        内容.append({'type':'text','text':'结构化结果：'+json.dumps(终态['structured'])})
    if 'diagnostic' in 终态 and 终态['diagnostic'] is not None:
        内容.append({'type':'text','text':终态['diagnostic']})
    return 创建用户消息({
        'content':内容,
        'source':{
            'kind':'subagent-settled',
            'form':'notice',
            'summary':截上下文摘要(摘要),
            'senderSessionId':子标识,
        },
    })
