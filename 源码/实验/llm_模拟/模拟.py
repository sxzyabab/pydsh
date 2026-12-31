'''无密钥的模拟模型路由：向 llm 注册 mock 提供方与同名模型。

每次调用都把配置里的一段固定文本流成一个文本块后正常停止，
不发起网络请求，也不读取任何凭据。
'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...模型后端.llm import 语言模型适配器
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['提供方标识','模型标识','默认回复','模拟配置','模拟适配器','模拟插件']

提供方标识='mock'#上游 MOCK_PROVIDER。线协议上的路由名，不译
模型标识='mock'#上游 MOCK_MODEL
默认回复='这是一条模拟模型的回复。'#上游默认回复的中文文案


class 模拟配置(BaseModel):
    '模拟路由的固定回复。缺席取默认，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    回复:str=Field(默认回复,alias='reply',min_length=1,description='每次模型调用都返回的文本')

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
    Config=模拟配置

    def __init__(自身,上下文:上下文,配置值:模拟配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.回复文本=配置值.回复
        自身.配置值=配置值

    def 初始化(自身):
        '登记适配器。注册句柄已把拆除绑在本纤程上，这里不再另收一份'
        自身.上下文.llm.注册适配器([提供方标识],模拟适配器(自身.回复文本))
