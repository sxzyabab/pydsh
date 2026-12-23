'''面向模型的 ask_user_question。问句交给用户提问服务，答案再作为普通工具结果送回'''
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from json import dumps as 编码
from ...内核.工具 import 工具定义工具
from ...模型后端.llm import harness错误
from ..用户提问 import 用户提问错误,提问参数非法,用户取消提问,委托调用方不可提问,提问请求
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行

__all__=['工具_询问用户插件']


class 提问工具错误(harness错误):
    '提问工具在工具结果边界的失败。码从领域类型映射，name 仍是宿主认的 UserQuestionError'
    def __init__(自身,消息:str,码:str):
        '宿主基类把 name 写成 HarnessError，这里换成提问工具的错误名'
        super().__init__(消息,码)
        自身.name='UserQuestionError'


################################ 模型可见契约 ################################

参数模式={
    'questions':{
        'type':'array',
        'required':True,
        'description':'继续之前要问用户的问题。',
        'items':{
            'type':'object',
            'additionalProperties':True,
            'properties':{
                'id':{'type':'string','required':True,'description':'这个问题的稳定 id；答案里会原样带回。'},
                'question':{'type':'string','required':True,'description':'要问用户的具体问题。'},
                'header':{'type':'string','description':'可选的短标题，例如“确认”或“选择模式”。'},
                'options':{
                    'type':'array',
                    'description':'可选的选项，展示给用户。若推荐其中一项，把它放在第一位，并在该标签后附加“（推荐）”。',
                    'items':{
                        'type':'object',
                        'additionalProperties':True,
                        'properties':{
                            'label':{'type':'string','required':True,'description':'面向用户的简短选项标签。'},
                            'description':{'type':'string','description':'用一句话说明取舍或影响。'},
                        },
                    },
                },
                'multi_select':{'type':'boolean','description':'用户是否可以选择多于一个选项。默认为 false。'},
            },
        },
    },
}

输出模式={
    'type':'object',
    'additionalProperties':False,
    'properties':{
        'answers':{
            'type':'array',
            'required':True,
            'items':{
                'type':'object',
                'additionalProperties':False,
                'properties':{
                    'id':{'type':'string','required':True},
                    'selected':{'type':'array','required':True,'items':{'type':'string'}},
                    'custom':{'type':'string'},
                },
            },
        },
    },
}


################################ 线协议转换 ################################

class 提问载荷工具:
    '''模型参数、提问服务请求与工具结果三处的线协议转换。

    三处都是线协议形状的 dict，模型侧用蛇形键，提问服务认 header、options 与
    multiSelect，所以这里只做键名改写，不给同一份数据另立进程内类型。'''
    可选题字段=(('header','header'),('options','options'),('multi_select','multiSelect'))#模型键到服务键

    @classmethod
    def 组装请求(类,参数:dict,智能体:object)->dict:
        '把模型参数里的问题改成提问服务的请求体。没给智能体时不写 agent 键'
        问题列表=[]
        for 题目 in 参数['questions']:
            问题载荷={'id':题目['id'],'question':题目['question']}
            #可选字段缺席与显式 null 都不写这个键，服务侧按没有处理
            for 模型键,服务键 in 类.可选题字段:
                if 模型键 in 题目 and 题目[模型键] is not None:
                    问题载荷[服务键]=题目[模型键]
            问题列表.append(问题载荷)
        请求={'questions':问题列表}
        if 智能体 is not None:
            请求['agent']=智能体
        return 请求

    @staticmethod
    def 组装答案(结果:dict)->dict:
        '把提问服务的答复收成工具结果。自定义答复缺席时不写 custom 键'
        答案列表=[]
        for 答案项 in 结果['answers']:
            答案载荷={'id':答案项['id'],'selected':list(答案项['selected'])}
            if 'custom' in 答案项 and 答案项['custom'] is not None:
                答案载荷['custom']=答案项['custom']
            答案列表.append(答案载荷)
        return {'answers':答案列表}

    @staticmethod
    def 渲染答案(_参数:object,结果值:object)->list:
        '模型看到的是工具结果的 JSON 文本'
        return [{'type':'text','text':编码(结果值,ensure_ascii=False)}]


################################ 插件 ################################

class 工具_询问用户插件:
    '登记工具。模型侧用蛇形字段，提问服务用原来的字段名'
    依赖=['tools','userQuestions']

    def __init__(自身,上下文:上下文):
        '记下上下文。这个工具没有配置项'
        自身.上下文=上下文

    def 初始化(自身):
        '服务启动时登记 ask_user_question'
        自身.上下文.tools.登记(工具定义工具.定义工具({
            'name':'ask_user_question',
            'description':'在继续之前，若需要确认、选择或缺失的信息，向用户提一个简短问题。',
            'parameters':参数模式,
            'output':{'schema':输出模式,'render':提问载荷工具.渲染答案},
            'execute':自身.执行提问,
        }))

    def 执行提问(自身,参数:dict,执行上下文:工具执行)->dict:
        '''把问题交给提问服务，再把答复收成工具结果。

        提问服务的领域失败在这里换成宿主认的错误码：服务进程内不带码，
        码只出现在这条工具结果边界上。用户取消仍交出取消码，不并进别的种类。'''
        请求=提问请求.从原始(提问载荷工具.组装请求(参数,执行上下文.智能体))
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


default=工具_询问用户插件
