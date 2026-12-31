'与协议无关的模型能力与推理力度'
from __future__ import annotations
lazy from ...llm import 标识构造工具

__all__=['模型信息工具']

关闭力度=标识构造工具.推理力度标识('off')
低力度=标识构造工具.推理力度标识('low')
高力度=标识构造工具.推理力度标识('high')
最大力度=标识构造工具.推理力度标识('max')

class 模型能力解析器:
    '一代连接快照下目录条目与精确模型的元数据组装'
    @staticmethod
    def 推理力度表()->tuple:
        '四档力度的展示元数据'
        return (
            {'id':关闭力度,'name':'关闭','description':'用于不需要推理的简单任务。'},
            {'id':低力度,'name':'低','description':'适合常规或对延迟敏感的任务。'},
            {'id':高力度,'name':'高','description':'大多数任务的默认平衡。'},
            {'id':最大力度,'name':'最大','description':'留给最难的质量优先任务。'},
        )

    @staticmethod
    def 仅关闭力度表()->tuple:
        '关闭思考时只剩一档'
        return (
            {'id':关闭力度,'name':'关闭','description':'用于不需要推理的简单任务。'},
        )

    @staticmethod
    def 找条目(连接:dict,模型:str)->dict|None:
        '在这一代目录里找同 id'
        for 条目 in 连接['models']:
            if 条目['id']==模型:
                return 条目
        return None

    @staticmethod
    def 目录(提供方:str,模型:dict)->dict:
        '通告一条目录条目'
        条目={
            'provider':提供方,
            'id':模型['id'],
            'name':模型['name'] if 'name' in 模型 and 模型['name'] is not None else 模型['id'],
            'inputModalities':模型['inputModalities'] if 'inputModalities' in 模型 and 模型['inputModalities'] is not None else ['text'],
        }
        if 'description' in 模型 and 模型['description'] is not None:
            条目['description']=模型['description']
        #档位由提供方在目录里给出，没有就是没有，不补默认
        if 模型.get('intelligence') is not None:
            条目['intelligence']=模型['intelligence']
        if 模型.get('priceTier') is not None:
            条目['priceTier']=模型['priceTier']
        return 条目

    @classmethod
    def 精确(类,连接:dict,提供方:str,模型:str)->dict:
        '按一代配置解析模型能力'
        #先在这一代目录里找同 id，没有窗口就用连接默认
        已配=类.找条目(连接,模型)
        窗口=已配['contextWindow'] if 已配 is not None and 'contextWindow' in 已配 and 已配['contextWindow'] is not None else 连接['defaultContextWindow']
        if 已配 is None:
            结果={'provider':提供方,'id':模型,'name':模型,'inputModalities':['text']}
        else:
            结果=类.目录(提供方,已配)
        结果['context']={'contextWindow':窗口}
        结果['defaultMaxTokens']=已配['maxTokens'] if 已配 is not None and 'maxTokens' in 已配 and 已配['maxTokens'] is not None else 连接['maxTokens']
        if 已配 is not None and 'systemPromptUpdate' in 已配 and 已配['systemPromptUpdate'] is not None:
            结果['systemPromptUpdate']=已配['systemPromptUpdate']
        if 已配 is not None and 'toolUpdate' in 已配 and 已配['toolUpdate'] is not None:
            结果['toolUpdate']=已配['toolUpdate']
        if 已配 is not None and 已配.get('intelligence') is not None:
            结果['intelligence']=已配['intelligence']
        if 已配 is not None and 已配.get('priceTier') is not None:
            结果['priceTier']=已配['priceTier']
        #思考关闭时只暴露 off；否则按连接默认力度选默认档，缺省为 high
        默认=连接['defaults']
        if 默认.get('thinking')=='disabled':
            结果['reasoning']={'efforts':list(类.仅关闭力度表()),'defaultEffort':关闭力度}
            return 结果
        力度=默认.get('reasoningEffort')
        if 力度=='off':
            默认力度=关闭力度
        elif 力度=='low':
            默认力度=低力度
        elif 力度=='max':
            默认力度=最大力度
        else:
            默认力度=高力度
        结果['reasoning']={'efforts':list(类.推理力度表()),'defaultEffort':默认力度}
        return 结果

class 模型信息工具:
    '目录条目与精确模型的元数据通告'
    @staticmethod
    def 目录模型信息(提供方:str,模型:dict)->dict:
        '通告一条目录条目'
        return 模型能力解析器.目录(提供方,模型)

    @staticmethod
    def 模型信息(连接:dict,提供方:str,模型:str)->dict:
        '按一代配置解析模型能力'
        return 模型能力解析器.精确(连接,提供方,模型)
