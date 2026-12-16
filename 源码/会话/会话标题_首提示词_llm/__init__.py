'首提示词模型标题提供方。强调包装是包住整行的星号；长度目标是词数或字数'
import re
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 紧凑json编码
from ..会话标题 import 归一化会话标题
from ..会话标题_llm import 解析会话标题模型配置,用模型生成会话标题,标题预备
from ..会话标题_llm import 会话标题模型错误

包名='@deepseek-ai/dsh-session-title-first-prompt-llm'
强调包装=re.compile(r'^(?P<marker>\*{1,3})(?P<inner>\S(?:.*\S)?)(?P=marker)\Z')

@数据类
class 首提示词标题配置:
    '共享的模型执行控件，加上这条提供方自己的词数和字数目标'
    执行:object
    目标词数:int
    目标字数:int

class 首提示词标题配置模式:
    '长度目标必填，执行控件交给共享校验'
    def 校验数据(自身,数据=None):
        '空对象过不了'
        return 解析配置({} if 数据 is None else 数据)

配置=首提示词标题配置模式()

__all__=['包名','会话标题_首提示词_llm插件','配置','首提示词标题配置']

def 断言目标(配置名,整数值):
    '校验一项正整数标题长度目标'
    if isinstance(整数值,bool) or not isinstance(整数值,int) or 整数值<=0:
        raise 会话标题模型错误('session-title-first-prompt-llm：'+配置名+' 必须是正整数')
    return 整数值

def 解析配置(配置值):
    '校验共享执行控件和本提供方的长度目标'
    if isinstance(配置值,首提示词标题配置):
        return 配置值
    if type(配置值) is not dict:
        raise 会话标题模型错误('session-title-llm：必须提供配置')
    if 'targetWords' not in 配置值 or 'targetCjkCharacters' not in 配置值:
        raise 会话标题模型错误('session-title-first-prompt-llm：targetWords 必须是正整数')
    执行=dict(配置值)
    目标词=执行.pop('targetWords')
    目标字=执行.pop('targetCjkCharacters')
    return 首提示词标题配置(解析会话标题模型配置(执行),断言目标('targetWords',目标词),断言目标('targetCjkCharacters',目标字))

def 选择推理力度(模型):
    '选用该路由支持的最低推理力度'
    if not isinstance(模型,dict):
        return None
    推理=模型.get('reasoning')
    if not isinstance(推理,dict):
        return None
    力度=推理.get('efforts')
    if not isinstance(力度,list) or len(力度)==0 or not isinstance(力度[0],dict):
        return None
    return 力度[0].get('id')

def 生成系统提示(配置):
    '从一条消息推导标题的语言感知系统指令'
    return '\n'.join([
        '根据给出的人类消息，为一次 AI 编程助手会话写一个简短标题。',
        '只在一行里返回标题，**使用自然语言的纯文本**，不要引号、前缀、解释、Markdown、XML 或终端控制码。不允许出现代码。',
        '使用消息所用的语言。',
        '非汉字语言大约 '+str(配置.目标词数)+' 个词，汉字大约 '+str(配置.目标字数)+' 个字。',
        '如果消息里几乎没有可命名的内容，仍然返回一个尽量短的标题，例如「问候」，不要解释。',
    ])

def 生成消息帧(消息列表):
    '把选定消息帧成 JSON，避免用户文本打断结构'
    return '根据下面这个人类消息 JSON 数组生成会话标题：\n'+紧凑json编码(消息列表)

def 从输出获取标题(文本):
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
    标记=匹配.group('marker')
    内部=匹配.group('inner')
    if 标记 is None or 内部 is None or 标记 in 内部:#内部仍含标记
        return 标题行
    return 内部

def 从响应获取标题(响应):
    '拒绝工具调用和达到上限，并从文本块取出非空标题'
    种类=响应.结束['kind']
    if 种类=='tool-calls':
        raise 会话标题模型错误('session-title-llm：标题输出只能包含文本')
    if 种类=='max-tokens':
        raise 会话标题模型错误('session-title-llm：标题输出达到了 maxOutputTokens')
    if 种类!='stop':
        raise 会话标题模型错误('session-title-llm：不支持的结束原因「'+str(种类)+'」')
    for 内容块 in 响应.块列表:
        if 内容块.get('type')=='tool-call':
            raise 会话标题模型错误('session-title-llm：标题输出只能包含文本')
    文本=' '.join(内容块['text'] for 内容块 in 响应.块列表 if 内容块.get('type')=='text')
    标题=归一化会话标题(从输出获取标题(文本),9007199254740991)
    if len(标题)==0:
        raise 会话标题模型错误('session-title-llm：标题模型没有产生文本')
    return 标题

class 会话标题_首提示词_llm插件:
    '登记 first-prompt 自动模式提供方'
    依赖=['sessionTitle','llm','sessions']
    Config=配置

    def __init__(自身,上下文,配置值):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        提供方名='session-title-first-prompt-llm'
        标题配置=解析配置(配置值)
        def 生成(请求):
            '只用第一条人类消息生成标题'
            if len(请求['messages'])==0:
                raise 会话标题模型错误('first-prompt 标题提供方需要一条人类消息')
            首条=请求['messages'][0]
            响应=用模型生成会话标题(上下文,标题配置.执行,请求,提供方名,标题预备(
                生成系统提示(标题配置),
                生成消息帧([首条]),
                [首条['seq']],
                选择推理力度,
            ))
            return {'title':从响应获取标题(响应),'messageSeqs':[首条['seq']],'model':响应.模型.成字典()}
        上下文.sessionTitle.登记提供方({'id':提供方名,'automatic':'first-prompt','generate':生成})

default=会话标题_首提示词_llm插件
