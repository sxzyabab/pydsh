'消息值类型、身份与不可变构造辅助'
import uuid#新消息身份
from .标识构造 import 消息标识
from .调用配置 import 结构化克隆

__all__=(#仅中文公开名
    '上下文摘要最大字符','截上下文摘要','冻结消息',
    '创建消息','创建用户消息','创建助手消息','创建系统消息','创建开发者消息','创建工具结果消息','是否词增量',
)

上下文摘要最大字符=120#通知摘要最大字符数

def 截上下文摘要(摘要):
    '把一条 notice 摘要限制到上下文摘要最大字符'
    if len(摘要)<=上下文摘要最大字符:
        return 摘要
    return 摘要[0:上下文摘要最大字符-1]+'…'#截断并加省略号

def 冻结消息(消息):
    '拆离一条身份已存在的消息'
    return 结构化克隆(消息)

def 创建消息(输入):
    '创建一条已标识消息并在发布前冻结'
    消息=dict(输入)
    消息['id']=消息标识(str(uuid.uuid4()))
    return 冻结消息(消息)

def 创建用户消息(输入):
    '创建一条已标识的用户角色消息并在发布前冻结'
    消息=dict(输入)
    消息['role']='user'
    return 创建消息(消息)

def 创建助手消息(输入):
    '创建一条已标识的模型产出助手消息并在发布前冻结'
    来源={'kind':'model'}
    来源.update(输入['source'])#提供方、模型、可选回放
    return 创建消息({
        'role':'assistant',
        'content':输入['content'],
        'source':来源,
    })

def 创建开发者消息(输入):
    '创建一条已标识的开发者角色消息并在发布前冻结'
    消息=dict(输入)
    消息['role']='developer'
    return 创建消息(消息)

def 创建系统消息(文本):
    '创建并冻结一条已标识的系统角色消息，承载已渲染系统提示词'
    return 创建消息({
        'role':'system',
        'content':[] if 文本=='' else [{'type':'text','text':文本}],#空串则无内容块
        'source':{'kind':'system-prompt'},
    })

def 创建工具结果消息(输入):
    '创建并冻结一条已标识的工具角色结果消息'
    return 创建消息({
        'role':'tool',
        'source':{'kind':'tool','callId':输入['callId']},
        'toolCallId':输入['callId'],
        'content':输入['content'],
        'isError':输入['isError'],
    })

def 是否词增量(流块):
    '流块是否携带可见模型输出'
    类型=流块['type']
    if 类型=='text-delta' or 类型=='reasoning-delta':
        return 流块['text']!=''
    if 类型=='tool-call-delta':
        return 流块['argumentsDelta']!='' or 'name' in 流块#参数增量或名字
    return False
