'''面向模型的 ask_user_question。问句交给用户提问服务，答案再作为普通工具结果送回'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated,NotRequired,TypedDict
lazy from dataclasses import dataclass as 数据类
lazy from json import dumps as 编码
lazy from ...内核.工具 import 工具执行,工具参数错误,线上键
lazy from ...工具.值 import 解析数据类,字段
lazy from ...模型后端.llm import harness错误
lazy from ..用户提问 import 用户提问错误,提问参数非法,用户取消提问,委托调用方不可提问,提问请求
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['工具_询问用户插件']


class 提问工具错误(harness错误):
    '提问工具在工具结果边界的失败。码从领域类型映射，name 仍是宿主认的 UserQuestionError'
    def __init__(自身,消息:str,码:str):
        '宿主基类把 name 写成 HarnessError，这里换成提问工具的错误名'
        super().__init__(消息,码)
        自身.name='UserQuestionError'


################################ 模型可见类型 ################################

@解析数据类(错误=工具参数错误)
class 提问选项:
    '一个可选项'
    标签:str=字段(键名='label')
    说明:str|None=字段(键名='description',默认值=None)


@解析数据类(错误=工具参数错误)
class 提问题目:
    '要问用户的一个问题'
    标识:str=字段(键名='id')
    问题:str=字段(键名='question')
    标题:str|None=字段(键名='header',默认值=None)
    选项:tuple[提问选项,...]=字段(键名='options',默认值=())
    可多选:bool|None=字段(键名='multi_select',默认值=None)


@数据类(frozen=True)
class 答案项:
    '一条答复'
    标识:str
    选中:tuple
    自定义:str|None=None

    def 转字典(自身)->dict:
        '写成线协议值；自定义答复缺席时不写 custom 键'
        结果={'id':自身.标识,'selected':list(自身.选中)}
        if 自身.自定义 is not None:
            结果['custom']=自身.自定义
        return 结果


@数据类(frozen=True)
class 答复结果:
    'ask_user_question 的输出'
    答案列表:tuple

    def 转字典(自身)->dict:
        '写成线协议值'
        return {'answers':[项.转字典() for 项 in 自身.答案列表]}


################################ 线协议转换 ################################

class 提问载荷工具:
    '模型参数、提问服务请求与工具结果三处的线协议转换'

    @staticmethod
    def 组装请求(题目列表:list,智能体:object)->dict:
        '把模型参数里的问题改成提问服务的请求体。没给智能体时不写 agent 键'
        问题列表=[]
        for 题目 in 题目列表:
            问题载荷={'id':题目.标识,'question':题目.问题}
            #可选字段缺席与显式 null 都不写这个键，服务侧按没有处理
            if 题目.标题 is not None:
                问题载荷['header']=题目.标题
            if len(题目.选项)>0:
                问题载荷['options']=[
                    {'label':选项.标签} if 选项.说明 is None else {'label':选项.标签,'description':选项.说明}
                    for 选项 in 题目.选项
                ]
            if 题目.可多选 is not None:
                问题载荷['multiSelect']=题目.可多选
            问题列表.append(问题载荷)
        请求={'questions':问题列表}
        if 智能体 is not None:
            请求['agent']=智能体
        return 请求

    @staticmethod
    def 组装答案(结果:dict)->答复结果:
        '把提问服务的答复收成结果对象'
        答案列表=[]
        for 一条 in 结果['answers']:
            自定义=一条['custom'] if 'custom' in 一条 and 一条['custom'] is not None else None
            答案列表.append(答案项(一条['id'],tuple(一条['selected']),自定义))
        return 答复结果(tuple(答案列表))


def 渲染答案(_问题列表:object,结果值:答复结果)->list:
    '模型看到的是工具结果的 JSON 文本'
    return [{'type':'text','text':编码(结果值.转字典(),ensure_ascii=False)}]


################################ 插件 ################################

class 工具_询问用户插件:
    '登记工具。模型侧用蛇形字段，提问服务用原来的字段名'
    依赖=['tools','userQuestions']

    def __init__(自身,上下文:上下文):
        '记下上下文。这个工具没有配置项'
        自身.上下文=上下文

    def 初始化(自身):
        '服务启动时登记 ask_user_question'

        @自身.上下文.tools.登记(名称='ask_user_question',渲染=渲染答案)
        def 提问(
            问题列表:Annotated[list[提问题目],线上键('questions'),'继续之前要问用户的问题。'],
            *,
            执行:工具执行,
        )->答复结果:
            '在继续之前，若需要确认、选择或缺失的信息，向用户提一个简短问题。'
            请求=提问请求.从原始(提问载荷工具.组装请求(问题列表,执行.智能体))
            try:
                结果=自身.上下文.userQuestions.提问(请求)
            except 用户取消提问 as 错误:
                raise 提问工具错误('用户取消了提问','ASK_CANCELLED') from 错误
            except 委托调用方不可提问 as 错误:
                raise 提问工具错误(str(错误),'DELEGATED_CALLER') from 错误
            except 提问参数非法 as 错误:
                raise 提问工具错误(str(错误),'INVALID_ARGS') from 错误
            except 用户提问错误 as 错误:
                raise 提问工具错误(str(错误),'TOOL_CONTEXT_UNAVAILABLE') from 错误
            return 提问载荷工具.组装答案(结果)

        return 提问


default=工具_询问用户插件
