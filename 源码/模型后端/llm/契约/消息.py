'消息值类型、身份与不可变构造辅助'
from __future__ import annotations
lazy import uuid#新消息身份
lazy from .标识构造 import 标识构造工具
lazy from .调用配置 import 调用配置工具

__all__=(#仅中文公开名
    '上下文摘要最大字符','消息工具',
)

上下文摘要最大字符=120#通知摘要最大字符数

class 消息工具:
    '消息摘要、身份铸造、冻结与流词判定的静态操作'
    @staticmethod
    def 截上下文摘要(摘要:str)->str:
        '把一条 notice 摘要限制到上下文摘要最大字符'
        if len(摘要)<=上下文摘要最大字符:
            return 摘要
        return 摘要[0:上下文摘要最大字符-1]+'…'#截断并加省略号

    @staticmethod
    def 冻结消息(消息:dict)->dict:
        '拆离一条身份已存在的消息'
        return 调用配置工具.结构化克隆(消息)

    @staticmethod
    def 创建消息(输入:dict)->dict:
        '创建一条已标识消息并在发布前冻结'
        消息=dict(输入)
        消息['id']=标识构造工具.消息标识(str(uuid.uuid4()))
        return 消息工具.冻结消息(消息)

    @staticmethod
    def 创建用户消息(输入:dict)->dict:
        '创建一条已标识的用户角色消息并在发布前冻结'
        消息=dict(输入)
        消息['role']='user'
        return 消息工具.创建消息(消息)

    @staticmethod
    def 创建助手消息(输入:dict)->dict:
        '创建一条已标识的模型产出助手消息并在发布前冻结'
        来源={'kind':'model'}
        来源.update(输入['source'])#提供方、模型、可选回放
        return 消息工具.创建消息({
            'role':'assistant',
            'content':输入['content'],
            'source':来源,
        })

    @staticmethod
    def 创建开发者消息(输入:dict)->dict:
        '创建一条已标识的开发者角色消息并在发布前冻结'
        消息=dict(输入)
        消息['role']='developer'
        return 消息工具.创建消息(消息)

    @staticmethod
    def 创建系统消息(文本:str)->dict:
        '创建并冻结一条已标识的系统角色消息，承载已渲染系统提示词'
        return 消息工具.创建消息({
            'role':'system',
            'content':[] if 文本=='' else [{'type':'text','text':文本}],#空串则无内容块
            'source':{'kind':'system-prompt'},
        })

    @staticmethod
    def 创建工具结果消息(输入:dict)->dict:
        '创建并冻结一条已标识的工具角色结果消息'
        return 消息工具.创建消息({
            'role':'tool',
            'source':{'kind':'tool','callId':输入['callId']},
            'toolCallId':输入['callId'],
            'content':输入['content'],
            'isError':输入['isError'],
        })

    @staticmethod
    def 是否词增量(流块:dict)->bool:
        '流块是否携带可见模型输出'
        类型=流块['type']
        if 类型=='text-delta' or 类型=='reasoning-delta':
            return 流块['text']!=''
        if 类型=='tool-call-delta':
            return 流块['argumentsDelta']!='' or 'name' in 流块#参数增量或名字
        return False
