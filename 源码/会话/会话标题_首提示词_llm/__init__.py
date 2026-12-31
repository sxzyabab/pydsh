'首提示词模型标题提供方。强调包装是包住整行的星号；长度目标是词数或字数'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from ...基础设施.通用工具 import 紧凑json编码,utf8字节数
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...模型后端.llm import 正常停止,工具调用停止,达到令牌上限
lazy from ..会话标题 import 标题文本工具
lazy from ..会话标题_llm import 会话标题模型策略,标题预备
lazy from ..会话标题_llm import 会话标题模型配置,会话标题模型错误
lazy from ...模型后端.辅助模型 import 辅助模型工具,任务声明
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...模型后端.llm import 已解析模型信息

包名='@deepseek-ai/dsh-session-title-first-prompt-llm'
强调包装=re.compile(r'^(?P<标记>\*{1,3})(?P<内部>\S(?:.*\S)?)(?P=标记)\Z')
__all__=['包名','会话标题_首提示词_llm插件','首提示词标题配置','首提示词标题配置模式']

@数据类(frozen=True)
class 首提示词标题配置:
    '共享的模型执行控件，加上这条提供方自己的词数和字数目标'
    执行:会话标题模型配置
    目标词数:int
    目标字数:int

    def 生成系统提示(自身)->str:
        '给标题模型的系统指令，长度目标取自本配置'
        return '\n'.join([
            '根据给出的人类消息，为一次 AI 编程助手会话写一个简短标题。',
            '只在一行里返回标题，**使用自然语言的纯文本**，不要引号、前缀、解释、Markdown、XML 或终端控制码。不允许出现代码。',
            '使用消息所用的语言。',
            f'非汉字语言大约 {自身.目标词数} 个词，汉字大约 {自身.目标字数} 个字。',
            '如果消息里几乎没有可命名的内容，仍然返回一个尽量短的标题，例如「问候」，不要解释。',
        ])

class 首提示词标题配置模式(BaseModel):
    '长度目标与共享执行控件都必填'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    最大输入字节:int=Field(alias='maxInputBytes',ge=1,description='一次标题请求的输入字节上限')
    最大输出令牌:int=Field(alias='maxOutputTokens',ge=1,description='标题模型的生成上限')
    超时毫秒:int=Field(alias='timeoutMs',ge=1,le=定时器延迟上限毫秒,description='一次标题请求的墙钟上限')
    目标词数:int=Field(alias='targetWords',ge=1,description='非汉字语言的目标词数')
    目标字数:int=Field(alias='targetCjkCharacters',ge=1,description='汉字的目标字数')

    def 转配置值(自身)->首提示词标题配置:
        '收成包内只读配置'
        执行=会话标题模型配置(自身.最大输入字节,自身.最大输出令牌,自身.超时毫秒)
        return 首提示词标题配置(执行,自身.目标词数,自身.目标字数)


class 首提示词标题工具:
    '首提示词标题生成用的纯变换：选推理力度、帧消息、解析模型输出'
    @staticmethod
    def 选择推理力度(模型:已解析模型信息)->str|None:
        '选用该路由支持的最低推理力度'
        推理=模型.推理
        if 推理 is None or len(推理.力度列表)==0:
            return None
        return 推理.力度列表[0].标识

    @staticmethod
    def 生成消息帧(消息列表:list)->str:
        '把选定消息帧成 JSON，避免用户文本打断结构'
        return '根据下面这个人类消息 JSON 数组生成会话标题：\n'+紧凑json编码(消息列表)

    @staticmethod
    def 从输出获取标题(文本:str)->str:
        '获取第一条非空行，并去掉包住整行的星号强调'
        标题行=''
        for 原始行 in re.split(r'\r?\n',文本):
            修剪行=原始行.strip()
            if len(修剪行)>0:
                标题行=修剪行
                break
        匹配=强调包装.match(标题行)
        if 匹配 is None:
            return 标题行
        标记=匹配.group('标记')
        内部=匹配.group('内部')
        if 标记 in 内部:#行内仍含强调标记时不剥壳
            return 标题行
        return 内部

    @staticmethod
    def 从响应获取标题(响应:object)->str:
        '拒绝工具调用和达到上限，并从文本块取出非空标题'
        if isinstance(响应.结束,工具调用停止):
            raise 会话标题模型错误('session-title-llm：标题输出只能包含文本')
        if isinstance(响应.结束,达到令牌上限):
            raise 会话标题模型错误('session-title-llm：标题输出达到了 maxOutputTokens')
        if not isinstance(响应.结束,正常停止):
            raise 会话标题模型错误(f'session-title-llm：不支持的结束原因「{响应.结束.种类}」')
        for 内容块 in 响应.块列表:
            if 'type' in 内容块 and 内容块['type']=='tool-call':
                raise 会话标题模型错误('session-title-llm：标题输出只能包含文本')
        文本=' '.join(内容块['text'] for 内容块 in 响应.块列表 if 'type' in 内容块 and 内容块['type']=='text')
        提取标题=首提示词标题工具.从输出获取标题(文本)
        标题=标题文本工具.归一化会话标题(提取标题,max(1,utf8字节数(提取标题)))
        if len(标题)==0:
            raise 会话标题模型错误('session-title-llm：标题模型没有产生文本')
        return 标题

class 会话标题_首提示词_llm插件:
    '登记 first-prompt 自动模式提供方'
    依赖=['sessionTitle','llm','sessions']
    Config=首提示词标题配置模式

    def __init__(自身,上下文:上下文,配置值:首提示词标题配置模式):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记首提示词标题提供方'
        上下文=自身.上下文
        配置值=自身.配置值
        提供方名='session-title-first-prompt-llm'
        标题配置=配置值.转配置值()
        槽位=辅助模型工具.绑定槽位(上下文,任务声明(
            'session-title','会话标题','auxiliary','lowest',
            'auxiliary-model-session-title',
        ))
        def 生成(请求:dict)->dict:
            '只用第一条人类消息生成标题'
            if len(请求['messages'])==0:
                raise 会话标题模型错误('first-prompt 标题提供方需要一条人类消息')
            首条=请求['messages'][0]
            预备=标题预备(
                标题配置.生成系统提示(),
                首提示词标题工具.生成消息帧([首条]),
                [首条['seq']],
                首提示词标题工具.选择推理力度,
            )
            响应=会话标题模型策略.用模型生成会话标题(上下文,标题配置.执行,请求,提供方名,预备,槽位)
            return {'title':首提示词标题工具.从响应获取标题(响应),'messageSeqs':[首条['seq']],'model':响应.模型.转字典()}
        上下文.sessionTitle.登记提供方({'id':提供方名,'automatic':'first-prompt','generate':生成})

default=会话标题_首提示词_llm插件
