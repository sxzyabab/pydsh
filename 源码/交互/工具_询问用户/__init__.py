'面向模型的 ask_user_question。问句交给用户提问服务，答案再作为普通工具结果送回'
import json
from ...内核.工具 import 定义工具
from ...模型后端.llm import harness错误
from ..用户提问 import 用户提问错误,提问参数非法,用户取消提问,委托调用方不可提问

__all__=['工具_询问用户插件']


class 提问工具错误(harness错误):
    '提问工具在工具结果边界的失败。码从领域类型映射，name 仍是宿主认的 UserQuestionError'
    def __init__(自身,消息,码):
        super().__init__(消息,码)
        自身.name='UserQuestionError'

描述='在继续之前，若需要确认、选择或缺失的信息，向用户提一个简短问题。'
可选题字段=(
    ('header','header'),
    ('options','options'),
    ('multi_select','multiSelect'),
)

class 工具_询问用户插件:
    '登记工具。模型侧用蛇形字段，提问服务用原来的字段名'
    依赖=['tools','userQuestions']

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '服务启动时登记 ask_user_question'
        上下文=自身.上下文
        def 渲染(_参数,结果值):
            return [{'type':'text','text':json.dumps(结果值,ensure_ascii=False)}]
        def 执行(参数,执行上下文):
            '蛇形问题交给 userQuestions，答案再收成工具结果'
            问题=[]
            for 题目 in 参数['questions']:
                一条={'id':题目['id'],'question':题目['question']}
                for 源键,缝键 in 可选题字段:
                    if 源键 in 题目 and 题目[源键] is not None:
                        一条[缝键]=题目[源键]
                问题.append(一条)
            请求={'questions':问题}
            if 执行上下文.智能体 is not None:
                请求['agent']=执行上下文.智能体
            try:
                结果=上下文.userQuestions.ask(请求)
            except 用户取消提问 as 错误:
                raise 提问工具错误('the user cancelled ask_user_question','ASK_CANCELLED') from 错误
            except 委托调用方不可提问 as 错误:
                raise 提问工具错误(str(错误),'DELEGATED_CALLER') from 错误
            except 提问参数非法 as 错误:
                raise 提问工具错误(str(错误),'INVALID_ARGS') from 错误
            except 用户提问错误 as 错误:
                raise 提问工具错误(str(错误),'TOOL_CONTEXT_UNAVAILABLE') from 错误
            答案=[]
            for 答案项 in 结果['answers']:
                一条={'id':答案项['id'],'selected':list(答案项['selected'])}
                if 'custom' in 答案项 and 答案项['custom'] is not None:
                    一条['custom']=答案项['custom']
                答案.append(一条)
            return {'answers':答案}
        #参数模式用蛇形名，执行时改回提问服务的字段
        上下文.tools.登记(定义工具({
            'name':'ask_user_question',
            'description':描述,
            'parameters':{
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
            },
            'output':{
                'schema':{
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
                },
                'render':渲染,
            },
            'execute':执行,
        }))

default=工具_询问用户插件
