'''无密钥的模拟模型路由：向 llm 注册 mock 提供方与同名模型。

每次调用都把配置里的一段固定文本流成一个文本块后正常停止，
不发起网络请求，也不读取任何凭据。
'''
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.schemastery import 字符串字段,字典字段
from ...模型后端.llm import 语言模型适配器
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['提供方标识','模型标识','默认回复','配置','模拟适配器','模拟插件']

提供方标识='mock'#上游 MOCK_PROVIDER。线协议上的路由名，不译
模型标识='mock'#上游 MOCK_MODEL
默认回复='这是一条模拟模型的回复。'#上游默认回复的中文文案

配置=字典字段(字典结构={
    'reply':字符串字段(最小长度=1,默认值=默认回复,描述='每次模型调用都返回的文本'),
})

class 模拟适配器(语言模型适配器):
    '每次调用都回一段固定文本的模拟提供方适配器'
    def __init__(自身,回复:str):
        '记下这条路由要回的那段文本'
        自身.回复=回复

    def 提供方简介(自身,提供方:str)->dict:
        '提供方在模型选择器里的显示元数据'
        return {'id':提供方,'name':'模拟'}

    def 列出模型(自身,提供方:str)->list:
        '只通告一条文本能力的模型。目录成员资格是建议性的，不阻断直接点名调用'
        return [{
            'provider':提供方,
            'id':模型标识,
            'name':'模拟模型',
            'inputModalities':['text'],
        }]

    def 流式(自身,选项:dict):
        '把固定回复流成一个文本块后正常停止。选项承载调用参数，本实现不读它'
        yield {'type':'block-start','index':0,'blockType':'text'}
        yield {'type':'text-delta','index':0,'text':自身.回复}
        yield {'type':'block-end','index':0,'block':{'type':'text','text':自身.回复}}
        yield {'type':'finish','reason':{'kind':'stop'}}

class 模拟插件:
    '向 llm 登记 mock 路由，随本纤程拆除'
    依赖=['llm']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        if 配置值 is None or 'reply' not in 配置值:
            自身.回复文本=默认回复
        else:
            自身.回复文本=配置值['reply']
        自身.配置值=配置值

    def 初始化(自身):
        '登记适配器。注册句柄已把拆除绑在本纤程上，这里不再另收一份'
        自身.上下文.llm.注册适配器([提供方标识],模拟适配器(自身.回复文本))
