'模型会话标题共享策略。帧是交给模型的人类消息 JSON；路由是提供方和模型'
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 紧凑json编码
from ...基础设施.通用工具 import utf8字节数
from ...模型后端.llm import 创建用户消息,块组装器

from ..会话标题 import 归一化会话标题,标题路由
from .异常 import 会话标题模型错误

会话标题超时码='SESSION_TITLE_TIMEOUT'
最大定时器延迟毫秒=2147483647#2**31-1
@数据类
class 会话标题模型配置:
    '一次标题请求的输入上限、输出上限、超时，以及可选的提供方和模型'
    最大输入字节:int
    最大输出令牌:int
    超时毫秒:int
    提供方:str=None
    模型:str=None

class 会话标题模型配置模式:
    '三项上限必填。提供方和模型要么一起给，要么都不给'
    def 校验数据(自身,数据=None):
        '空对象过不了，因为三项上限没有缺省'
        return 解析会话标题模型配置({} if 数据 is None else 数据)

def 断言正整数(配置名,整数值):
    '校验一项正整数上限'
    if isinstance(整数值,bool) or not isinstance(整数值,int) or 整数值<=0:
        raise 会话标题模型错误('session-title-llm：'+配置名+' 必须是正整数')

def 解析会话标题模型配置(配置):
    '校验模型标题策略。未知键拒绝'
    if isinstance(配置,会话标题模型配置):
        return 配置
    if 配置 is None or type(配置) is not dict:
        raise 会话标题模型错误('session-title-llm：必须提供配置')
    允许={'maxInputBytes','maxOutputTokens','timeoutMs','provider','model'}
    for 键名 in 配置.keys():
        if 键名 not in 允许:
            raise 会话标题模型错误('session-title-llm：未知配置键「'+str(键名)+'」')
    for 键名 in ('maxInputBytes','maxOutputTokens','timeoutMs'):
        if 键名 not in 配置:
            raise 会话标题模型错误('session-title-llm：'+键名+' 必须是正整数')
        断言正整数(键名,配置[键名])
    if 配置['timeoutMs']>最大定时器延迟毫秒:
        raise 会话标题模型错误('session-title-llm：timeoutMs 不得超过 '+str(最大定时器延迟毫秒))
    有提供方='provider' in 配置 and 配置['provider'] is not None
    有模型='model' in 配置 and 配置['model'] is not None
    if 有提供方!=有模型:
        raise 会话标题模型错误('session-title-llm：provider 与 model 必须同时提供')
    提供方=None
    模型=None
    if 有提供方:
        提供方=配置['provider']
        模型=配置['model']
        if type(提供方) is not str or len(提供方)==0 or type(模型) is not str or len(模型)==0:
            raise 会话标题模型错误('session-title-llm：provider 与 model 覆盖必须是非空字符串')
    return 会话标题模型配置(配置['maxInputBytes'],配置['maxOutputTokens'],配置['timeoutMs'],提供方,模型)

@数据类(frozen=True)
class 标题预备:
    '一次标题模型调用的系统提示、输入、来源序号和推理力度选择'
    系统:str
    输入:str
    消息序号:list
    选择推理力度:object

@数据类(frozen=True)
class 标题生成响应:
    '模型返回的块、结束原因和路由。交给标题提供方前，路由再组回字典'
    块列表:list
    结束:object
    模型:标题路由

def 解析路由(配置,请求):
    '显式成对覆盖，否则用请求里记下的路由'
    if 配置.提供方 is not None and 配置.模型 is not None:
        return 标题路由(配置.提供方,配置.模型)
    if 'route' not in 请求 or 请求['route'] is None:
        raise 会话标题模型错误('session-title-llm：没有已记录的请求路由；请同时配置 provider 与 model')
    请求路由=请求['route']
    return 标题路由(请求路由['provider'],请求路由['model'])

def 终端结束(结束):
    '失败与中止抛出；停、工具、达到上限交给提供方解释'
    种类=结束.get('kind') if isinstance(结束,dict) else None
    if 种类 in ('stop','tool-calls','max-tokens'):
        return 结束
    if 种类=='error' or 种类=='aborted':
        故障=结束.get('failure') if isinstance(结束,dict) else None
        if not isinstance(故障,dict):
            故障={}
        说明=故障['message'] if 'message' in 故障 and isinstance(故障['message'],str) and len(故障['message'])>0 else '模型标题请求失败'
        raise 会话标题模型错误('session-title-llm：'+说明)
    raise 会话标题模型错误('session-title-llm：不支持的结束原因「'+str(种类)+'」')

def 不改推理力度(模型):
    '这条登记路径不改推理力度'
    return None

def 登记会话标题模型提供方(上下文,配置,标识,自动模式,选消息):
    '把选消息交给调用方。这里只校验执行控件，不管各提供方自己的长度目标'
    标题配置=解析会话标题模型配置(配置)
    def 系统提示():
        '没有单独长度目标时，只要求短标题和消息所用的语言'
        return '\n'.join([
            '根据给出的人类消息，为一次 AI 编程助手会话写一个简短标题。',
            '只在一行里返回标题，**使用自然语言的纯文本**，不要引号、前缀、解释、Markdown、XML 或终端控制码。不允许出现代码。',
            '使用消息所用的语言。',
        ])
    def 生成(请求):
        '选消息、帧成输入，再解释文本结果'
        选中=选消息(请求['messages'])
        帧='根据下面这个人类消息 JSON 数组生成会话标题：\n'+紧凑json编码(选中)
        响应=用模型生成会话标题(上下文,标题配置,请求,标识,标题预备(
            系统提示(),
            帧,
            [消息项['seq'] for 消息项 in 选中],
            不改推理力度,
        ))
        if 响应.结束['kind']=='max-tokens':
            raise 会话标题模型错误('session-title-llm：标题输出达到了 maxOutputTokens')
        if 响应.结束['kind']=='tool-calls':
            raise 会话标题模型错误('session-title-llm：标题模型意外请求了工具')
        for 内容块 in 响应.块列表:
            if 内容块.get('type')=='tool-call':
                raise 会话标题模型错误('session-title-llm：标题输出只能包含文本')
        文本=' '.join(内容块['text'] for 内容块 in 响应.块列表 if 内容块.get('type')=='text')
        标题=归一化会话标题(文本,2**53-1)
        if len(标题)==0:
            raise 会话标题模型错误('session-title-llm：标题模型没有产生文本')
        return {'title':标题,'messageSeqs':[消息项['seq'] for 消息项 in 选中],'model':响应.模型.成字典()}
    上下文.sessionTitle.登记提供方({'id':标识,'automatic':自动模式,'generate':生成})

def 用模型生成会话标题(上下文,配置,请求,标题提供方标识,预备):
    '执行提供方预备好的辅助标题请求，不解释标题正文'
    if len(预备.消息序号)==0:
        raise 会话标题模型错误('session-title-llm：至少需要一条来源消息')
    输入字节=utf8字节数(预备.输入)
    if 输入字节>配置.最大输入字节:
        raise 会话标题模型错误('session-title-llm：输入为 '+str(输入字节)+' 字节，超过 maxInputBytes '+str(配置.最大输入字节))
    路由=解析路由(配置,请求)
    消息=[创建用户消息({'content':[{'type':'text','text':预备.输入}],'source':{'kind':'dsh-session-title-llm'}})]
    最大令牌=配置.最大输出令牌
    def 选择控件(控件,模型信息):
        '把提供方选出的推理力度并进控件'
        力度=预备.选择推理力度(模型信息)
        结果=dict(控件)
        if 力度 is not None:
            结果['reasoningEffort']=力度
        return 结果
    调用=上下文.llm.准备调用({'provider':路由.提供方,'model':路由.模型,'maxTokens':最大令牌},选择控件)
    选项={**调用['config'],'messages':消息,'system':预备.系统,'sessionId':请求['session'].id,'purpose':'session-title'}
    记录={'titleProvider':标题提供方标识,'messageSeqs':list(预备.消息序号),'route':路由.成字典(),'system':预备.系统,'messages':消息,'maxTokens':最大令牌}
    if 'reasoningEffort' in 调用['config']:
        记录['reasoningEffort']=调用['config']['reasoningEffort']
    请求['session'].append('session/title-llm-request',记录)
    组装器=块组装器()
    for 内容块 in 调用['stream'](选项):
        组装器.推入(内容块)
    return 标题生成响应(组装器.块列表(),终端结束(组装器.结束),路由)

包名='@deepseek-ai/dsh-session-title-llm'
__all__=['包名','会话标题超时码','会话标题模型配置','会话标题模型配置模式','解析会话标题模型配置','登记会话标题模型提供方','用模型生成会话标题','会话标题模型错误']
