'把在线 LLM 注册表投影为浏览器模型名录'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..异常 import 会话控制器错误
lazy from .模型选择投影 import 模型选择
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['模型名录工具']

class 模型名录工具:
    '把 LLM 注册表投影成浏览器模型名录的工具'

    @staticmethod
    def 构建(上下文:上下文,默认选择:模型选择|None=None)->dict:
        '无需会话即可构建模型名录。提供方与返回名录项为 dict，模型条目为模型信息值对象'
        if 默认选择 is None:
            默认记录=上下文.agentDefaultModel.当前选择()
            默认选择=模型选择(默认记录.提供方,默认记录.模型,默认记录.推理力度)
        elif not isinstance(默认选择,模型选择):
            raise 会话控制器错误('模型名录的默认选择必须是模型选择对象')
        提供方列表=上下文.llm.列出提供方()
        组列表=[]
        失败列表=[]
        #每个提供方列出模型；这一家失败只记一条，其余继续
        for 提供方 in 提供方列表:
            try:
                模型列表=上下文.llm.列出模型(提供方['id'])
                条目表=[]
                for 模型 in 模型列表:
                    解析=上下文.llm.解析模型信息(提供方['id'],模型.标识)
                    推理=None
                    if 解析.推理 is not None:
                        推理块=解析.推理
                        努力列表=[]
                        for 努力项 in 推理块.力度列表:
                            努力={'id':努力项.标识,'name':努力项.名称}
                            if 努力项.描述 is not None:
                                努力['description']=努力项.描述
                            努力列表.append(努力)
                        推理={'efforts':努力列表}
                        if 推理块.默认力度 is not None:
                            推理['defaultEffort']=推理块.默认力度
                    条目={'id':模型.标识,'name':模型.名称,'provider':提供方['id']}
                    if 模型.描述 is not None:
                        条目['description']=模型.描述
                    if 解析.输入模态 is not None:
                        条目['inputModalities']=list(解析.输入模态)
                    if 解析.智力 is not None:
                        条目['intelligence']=解析.智力
                    if 解析.价位 is not None:
                        条目['priceTier']=解析.价位
                    if 推理 is not None:
                        条目['reasoning']=推理
                    条目表.append(条目)
                if len(条目表)>0:
                    组列表.append({'id':提供方['id'],'name':提供方['name'],'models':条目表})
            except (OSError,ValueError,TypeError,KeyError,AttributeError) as 错误:
                失败列表.append({'id':提供方['id'],'name':提供方['name'],'message':str(错误)})
        return {
            'default':默认选择.转字典(),
            'routableProviders':[提供方['id'] for 提供方 in 提供方列表],
            'groups':组列表,
            'failures':失败列表,
        }
