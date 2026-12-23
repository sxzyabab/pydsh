'模型会话标题共享策略。帧是交给模型的人类消息 JSON；路由是提供方和模型'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 紧凑json编码
from ...基础设施.通用工具 import utf8字节数
from ...工具.值 import 解析数据类,字段
from ...工具.超时 import 定时器延迟上限毫秒
from ...模型后端.llm import (
    消息工具,
    块组装器,
    错误结束,
    中止结束,
    正常停止,
    达到令牌上限,
    工具调用停止,
)
from ..会话标题 import 归一化会话标题,标题路由
from . import (
    异常,
)
from .异常 import 会话标题模型错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...模型后端.llm import 已解析模型信息,结束原因

__all__=[
    '包名',
    '会话标题超时码',
    '会话标题模型配置',
    '会话标题模型配置模式',
    '会话标题模型策略',
    '标题预备',
    '会话标题模型错误',
]

会话标题超时码='SESSION_TITLE_TIMEOUT'
包名='@deepseek-ai/dsh-session-title-llm'

@解析数据类(错误=会话标题模型错误)
class 会话标题模型配置:
    '一次标题请求的输入上限、输出上限、超时，以及可选的提供方和模型'
    最大输入字节:int=字段(键名='maxInputBytes',最小值=1)
    最大输出令牌:int=字段(键名='maxOutputTokens',最小值=1)
    超时毫秒:int=字段(键名='timeoutMs',最小值=1,最大值=定时器延迟上限毫秒)
    提供方:str|None=字段(键名='provider',最小长度=1,默认值=None)
    模型:str|None=字段(键名='model',最小长度=1,默认值=None)

    def __post_init__(自身):
        '提供方与模型必须同时给出或同时缺席'
        if (自身.提供方 is None)!=(自身.模型 is None):
            raise 会话标题模型错误('session-title-llm：provider 与 model 必须同时提供')

    def 解析路由(自身,请求:dict)->标题路由:
        '显式成对覆盖，否则用请求里记下的路由'
        if 自身.提供方 is not None and 自身.模型 is not None:
            return 标题路由(自身.提供方,自身.模型)
        if 'route' not in 请求 or 请求['route'] is None:
            raise 会话标题模型错误('session-title-llm：没有已记录的请求路由；请同时配置 provider 与 model')
        请求路由=请求['route']
        return 标题路由(请求路由['provider'],请求路由['model'])

class 会话标题模型配置模式:
    '三项上限必填。提供方和模型要么一起给，要么都不给'
    @staticmethod
    def 校验数据(数据:dict|None=None)->会话标题模型配置:
        '空对象过不了，因为三项上限没有缺省'
        return 会话标题模型配置.解析({} if 数据 is None else 数据)

@数据类
class 标题预备:
    '一次标题模型调用的系统提示、输入、来源序号和推理力度选择；含回调，保持普通记录'
    系统:str
    输入:str
    消息序号:tuple
    选择推理力度:object

    def __post_init__(自身):
        '来源序号收成只读元组，外部构造仍可传列表'
        自身.消息序号=tuple(自身.消息序号)

    def 选择控件(自身,控件:dict,模型信息:已解析模型信息)->dict:
        '把提供方选出的推理力度并进控件'
        力度=自身.选择推理力度(模型信息)
        结果=dict(控件)
        if 力度 is not None:
            结果['reasoningEffort']=力度
        return 结果

@数据类(frozen=True)
class 标题生成响应:
    '模型返回的块、结束原因和路由。交给标题提供方前，路由再组回字典'
    块列表:tuple
    结束:正常停止 |工具调用停止 |达到令牌上限
    模型:标题路由

    @staticmethod
    def 确认结束(结束:结束原因)->正常停止|工具调用停止|达到令牌上限:
        '失败与中止抛出；停、工具、达到上限交给提供方解释，其余结束种类拒绝'
        match 结束:
            case 正常停止() | 工具调用停止() | 达到令牌上限():
                return 结束
            case 错误结束() | 中止结束():
                raise 会话标题模型错误(f'session-title-llm：{结束.失败消息}')
            case _:
                raise 会话标题模型错误(f'session-title-llm：无法识别的结束原因「{结束!r}」')

    @classmethod
    def 从组装结果(类,组装器:块组装器,路由:标题路由)->标题生成响应:
        '收下组装好的块列表与路由，结束原因在这里归并'
        块列表=tuple(组装器.块列表())
        结束=类.确认结束(组装器.结束)
        return 类(块列表,结束,路由)

    def 含工具调用(自身)->bool:
        '响应里出现工具调用块时为真'
        for 内容块 in 自身.块列表:
            if 内容块.get('type')=='tool-call':
                return True
        return False

    def 取文本(自身)->str:
        '按流顺序用空格连接文本块，忽略其余块'
        文本块列表=[]
        for 内容块 in 自身.块列表:
            if 内容块.get('type')=='text':
                文本块列表.append(内容块['text'])
        return ' '.join(文本块列表)

class 会话标题模型策略:
    '模型会话标题共享策略：提供方登记与预备请求执行'
    @classmethod
    def 登记会话标题模型提供方(类,上下文:上下文,配置:dict|None,标识:str,自动模式:str,选消息:可调用):
        '把选消息交给调用方。这里只校验执行控件，不管各提供方自己的长度目标'
        标题配置=会话标题模型配置.解析(配置)
        def 系统提示()->str:
            '没有单独长度目标时，只要求短标题和消息所用的语言'
            return '\n'.join([
                '根据给出的人类消息，为一次 AI 编程助手会话写一个简短标题。',
                '只在一行里返回标题，**使用自然语言的纯文本**，不要引号、前缀、解释、Markdown、XML 或终端控制码。不允许出现代码。',
                '使用消息所用的语言。',
            ])
        def 不改推理力度(模型:已解析模型信息):
            '这条登记路径不改推理力度'
            return None
        def 生成(请求:dict)->dict:
            '选消息、帧成输入，再解释文本结果'
            选中=选消息(请求['messages'])
            帧='根据下面这个人类消息 JSON 数组生成会话标题：\n'+紧凑json编码(选中)
            来源序号=[消息项['seq'] for 消息项 in 选中]
            预备=标题预备(系统提示(),帧,来源序号,不改推理力度)
            响应=类.用模型生成会话标题(上下文,标题配置,请求,标识,预备)
            if isinstance(响应.结束,达到令牌上限):
                raise 会话标题模型错误('session-title-llm：标题输出达到了 maxOutputTokens')
            if isinstance(响应.结束,工具调用停止):
                raise 会话标题模型错误('session-title-llm：标题模型意外请求了工具')
            if 响应.含工具调用():
                raise 会话标题模型错误('session-title-llm：标题输出只能包含文本')
            文本=响应.取文本()
            标题=归一化会话标题(文本,max(1,utf8字节数(文本)))
            if len(标题)==0:
                raise 会话标题模型错误('session-title-llm：标题模型没有产生文本')
            return {'title':标题,'messageSeqs':来源序号,'model':响应.模型.转字典()}
        提供方登记={'id':标识,'automatic':自动模式,'generate':生成}
        上下文.sessionTitle.登记提供方(提供方登记)

    @staticmethod
    def 用模型生成会话标题(上下文:上下文,配置:会话标题模型配置,请求:dict,标题提供方标识:str,预备:标题预备)->标题生成响应:
        '执行提供方预备好的辅助标题请求，不解释标题正文'
        if len(预备.消息序号)==0:
            raise 会话标题模型错误('session-title-llm：至少需要一条来源消息')
        输入字节=utf8字节数(预备.输入)
        if 输入字节>配置.最大输入字节:
            raise 会话标题模型错误(f'session-title-llm：输入为 {输入字节} 字节，超过 maxInputBytes {配置.最大输入字节}')
        路由=配置.解析路由(请求)
        消息=[消息工具.创建用户消息({'content':[{'type':'text','text':预备.输入}],
            'source':{'kind':'dsh-session-title-llm'}})]
        最大令牌=配置.最大输出令牌
        调用控件={'provider':路由.提供方,'model':路由.模型,'maxTokens':最大令牌}
        调用=上下文.llm.准备调用(调用控件,预备.选择控件)
        选项={**调用['config'],'messages':消息,'system':预备.系统,
            'sessionId':请求['session'].id,'purpose':'session-title'}
        记录={'titleProvider':标题提供方标识,
            'messageSeqs':list(预备.消息序号),
            'route':路由.转字典(),
            'system':预备.系统,
            'messages':消息,
            'maxTokens':最大令牌}
        if 'reasoningEffort' in 调用['config']:
            记录['reasoningEffort']=调用['config']['reasoningEffort']
        请求['session'].append('session/title-llm-request',记录)
        组装器=块组装器()
        for 内容块 in 调用['stream'](选项):
            组装器 << 内容块
        return 标题生成响应.从组装结果(组装器,路由)
