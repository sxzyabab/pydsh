'循环、会话日志与插件共用的规范、提供方中立消息与流式词表'
from __future__ import annotations
lazy import math
lazy from dataclasses import dataclass as 数据类
lazy from functools import partial as 偏函数
lazy from typing import Literal,NotRequired,TypedDict
lazy from ....基础设施.通用工具 import 是否整值数
lazy from ....工具.值 import 解析数据类,字段
lazy from ..异常 import 语言模型错误

__all__=(
    '语言模型失败',
    '文本块','推理块','图片块','文件块','工具调用块','工具追加块','工具移除块',
    '用户消息来源','模型消息来源','工具消息来源','系统提示词消息来源','消息来源',
    '消息','用户消息','助手消息','系统消息','开发者消息','工具结果消息','请求用户输入',
    '文本模态','图片模态','模型模态',
    '正常停止','工具调用停止','达到令牌上限',
    '结束原因','失败结束','错误结束','中止结束',
    '令牌用量','图片请求价格','提供方简介','可配置提供方','本地认证',
    '模型发现请求','发现到的模型','模型信息','模型上下文',
    '模型描述',
    '推理力度信息','模型推理信息','已解析模型信息',
    '系统提示词更新','工具更新','工具历史更新','工具历史','图片请求预算','回放信封','工具模式','生成选项',
)

class 语言模型失败(TypedDict):
    '可序列化的提供方或传输失败事实。政策决定它们是否可重试'
    message:str
    code:str
    status:NotRequired[int]
    providerRetryAfterMs:NotRequired[float]
    requestId:NotRequired[str]
    offloadImages:NotRequired[int]

class 文本块(TypedDict):
    '对最终用户可见的纯文本'
    type:Literal['text']
    text:str

class 推理块(TypedDict):
    '推理内容，与可见文本分开'
    type:Literal['reasoning']
    text:str

class 图片块(TypedDict):
    '持久的栅格图片引用。offloaded 为真时走占位文本'
    type:Literal['image']
    attachment:dict
    offloaded:NotRequired[Literal[True]]

class 文件块(TypedDict):
    '持久的逐字文件引用。请求组装投影为句柄文本'
    type:Literal['file']
    attachment:dict

class 工具调用块(TypedDict):
    '模型请求的一次工具调用'
    type:Literal['tool-call']
    id:str
    name:str
    arguments:str

class 工具追加块(TypedDict):
    '从开发者事件所引用请求头里激活一条工具定义'
    type:Literal['tool-addition']
    toolName:str

class 工具移除块(TypedDict):
    '按会话本地名记录一次工具的动态移除'
    type:Literal['tool-removal']
    toolName:str

class 用户消息来源(TypedDict):
    '用户产出的消息来源'
    kind:Literal['user']

class 模型消息来源(TypedDict):
    '模型产出的消息来源'
    kind:Literal['model']
    provider:str
    model:str
    replayState:NotRequired[dict]

class 工具消息来源(TypedDict):
    '工具产出的消息来源'
    kind:Literal['tool']
    callId:str

class 系统提示词消息来源(TypedDict):
    '系统角色消息的必需来源'
    kind:Literal['system-prompt']

消息来源=用户消息来源|模型消息来源|工具消息来源|系统提示词消息来源

class 消息(TypedDict):
    '提供方中立的对话消息'
    id:str
    role:Literal['system','user','assistant','developer']
    content:list
    source:消息来源

class 用户消息(消息):
    '用户角色消息'
    role:Literal['user']

class 助手消息(消息):
    '模型产出的助手消息'
    role:Literal['assistant']
    source:模型消息来源

class 系统消息(消息):
    '已渲染系统提示词。空 content 表示没有系统提示词'
    role:Literal['system']
    source:系统提示词消息来源

class 开发者消息(消息):
    '按对话顺序的增量会话变更，目前是工具追加与移除'
    role:Literal['developer']

class 工具结果消息(TypedDict):
    '一等工具角色消息，承载一次工具调用的结果'
    id:str
    role:Literal['tool']
    content:list
    source:工具消息来源
    toolCallId:str
    isError:bool
    isError:NotRequired[bool]

class 请求用户输入(TypedDict):
    '一次请求的用户输入。没有持久会话身份或来源'
    role:Literal['user']
    content:list

文本模态='text'
图片模态='image'
模型模态=(文本模态,图片模态)

class 结束原因:
    '一次模型流尝试的终止原因'
    @classmethod
    def 从原始(类,原始:object)->结束原因:
        '把流协议 finish 块的原始原因字典解析成对应的只读值'
        if not isinstance(原始,dict):
            raise 语言模型错误('模型结束原因必须是对象','MALFORMED_RESPONSE')
        种类=原始.get('kind')
        if 种类=='stop':
            return 正常停止()
        if 种类=='tool-calls':
            return 工具调用停止()
        if 种类=='max-tokens':
            return 达到令牌上限()
        if 种类=='error':
            return 错误结束.解析(原始.get('failure'))
        if 种类=='aborted':
            return 中止结束.解析(原始.get('failure'))
        raise 语言模型错误('模型结束原因无法识别：'+repr(种类),'MALFORMED_RESPONSE')

@数据类(frozen=True)
class 正常停止(结束原因):
    '模型正常完成。没有工具调用，也没有被截断'
    种类='stop'

@数据类(frozen=True)
class 工具调用停止(结束原因):
    '模型停止是为了调用工具'
    种类='tool-calls'

@数据类(frozen=True)
class 达到令牌上限(结束原因):
    '模型输出达到令牌上限而停止'
    种类='max-tokens'

@解析数据类(错误=偏函数(语言模型错误,码='MALFORMED_RESPONSE'))
class 失败结束(结束原因):
    '模型因失败或中止结束时的失败事实'
    失败消息:str=字段(键名='message',最小长度=1)
    失败码:str=字段(键名='code',最小长度=1)
    失败状态:int|None=字段(键名='status',最小值=100,最大值=599,默认值=None)
    重试等待毫秒:float|None=字段(键名='providerRetryAfterMs',正数=True,默认值=None)
    请求标识:str|None=字段(键名='requestId',最小长度=1,默认值=None)
    卸载图片数:int|None=字段(键名='offloadImages',最小值=1,默认值=None)

@数据类(frozen=True)
class 错误结束(失败结束):
    '模型因失败结束'
    种类='error'

@数据类(frozen=True)
class 中止结束(失败结束):
    '模型因中止结束'
    种类='aborted'

class 令牌用量(TypedDict):
    '一次模型调用的 token 记账。计数字段互斥，缓存字段可选'
    inputTokens:int
    outputTokens:int
    totalTokens:NotRequired[int]
    cacheReadTokens:NotRequired[int]
    cacheWriteTokens:NotRequired[int]
    reasoningTokens:NotRequired[int]

class 图片请求价格(TypedDict):
    '一条精确模型路由下，一次有序图片出现的请求价格'
    visualTokens:int
    text:str

class 提供方简介(TypedDict):
    '一条已注册提供方路由的显示元数据'
    id:str
    name:str

class 本地认证(TypedDict):
    '配置里没有凭证引用时，路由自己做的认证'
    env:list
    oauth:bool

class 可配置提供方(TypedDict):
    '适配器插件可通过配置激活的一条提供方路由'
    provider:str
    displayName:str
    settingsNs:str
    settingsPath:list
    declared:NotRequired[bool]
    defaultBaseURL:NotRequired[str]
    baseURLEnv:NotRequired[list]
    nativeAuth:NotRequired[本地认证]
    error:NotRequired[str]

class 模型发现请求(TypedDict):
    '对配置尚未存储的提供方端点的一次询问'
    provider:NotRequired[str]
    baseURL:NotRequired[str]
    api:NotRequired[str]
    apiKey:NotRequired[str]

class 发现到的模型(TypedDict):
    '端点关于自身报告的一个模型'
    id:str
    name:NotRequired[str]
    contextWindow:NotRequired[int]
    maxTokens:NotRequired[int]
    inputModalities:NotRequired[list]

模型档位取值=('低','中','高')

class 档位校验工具:
    '智力与价位档位校验'
    @staticmethod
    def 校验档位(值:str)->str:
        '智力与价位只收低中高三档。档位是相对描述，不是具体数值'
        if 值 not in 模型档位取值:
            raise ValueError('必须是 '+'、'.join(模型档位取值)+' 之一')
        return 值

@解析数据类(错误=偏函数(语言模型错误,码='INVALID_MODEL_INFO'))
class 模型描述:
    '一个模型的描述。提供方侧的一切模型描述类都继承它，不再各写一份'
    提供方:str=字段(键名='provider')
    标识:str=字段(键名='id',最小长度=1)
    名称:str=字段(键名='name',最小长度=1)
    描述:str|None=字段(键名='description',默认值=None)
    输入模态:tuple[str, ...]|None=字段(键名='inputModalities',默认值=None)
    智力:str|None=字段(键名='intelligence',默认值=None,校验=档位校验工具.校验档位)
    价位:str|None=字段(键名='priceTier',默认值=None,校验=档位校验工具.校验档位)

@解析数据类(错误=偏函数(语言模型错误,码='INVALID_CATALOG'))
class 模型信息(模型描述):
    '适配器发现的一个模型。目录成员资格是建议性的'

    @classmethod
    def 从原始(类,提供方:str,原始:object)->模型信息:
        '校验适配器列出的一条原始模型字典并收成只读值'
        if not isinstance(原始,dict):
            raise 语言模型错误(
                f'适配器为提供方 "{提供方}" 返回了非法或重复的模型元数据','INVALID_CATALOG')
        描述非法='description' in 原始 and not isinstance(原始['description'],str)
        标识=原始.get('id')
        名称=原始.get('name')
        提供方合法=isinstance(原始.get('provider'),str) and 原始.get('provider')==提供方
        非法=(not 提供方合法
            or not isinstance(标识,str) or len(标识)==0
            or not isinstance(名称,str) or len(名称)==0
            or 描述非法)
        if 非法:
            raise 语言模型错误(
                f'适配器为提供方 "{提供方}" 返回了非法或重复的模型元数据','INVALID_CATALOG')
        return 类(
            提供方,
            标识,
            名称,
            原始['description'] if 'description' in 原始 else None,
            tuple(原始['inputModalities']) if 'inputModalities' in 原始 else None,
            原始['intelligence'] if 原始.get('intelligence') is not None else None,
            原始['priceTier'] if 原始.get('priceTier') is not None else None,
        )

class 图片请求预算(TypedDict):
    '一条精确视觉路由按请求版本字节执行的请求图预算'
    representation:Literal['raw','base64']
    maxBytes:NotRequired[int]
    maxImages:NotRequired[int]
    byteQuantum:NotRequired[int]
    countQuantum:NotRequired[int]

class 回放信封(TypedDict):
    '成功响应的适配器私有回放状态，随终止 finish 块保存'
    response:object
    blocks:NotRequired[list]

@解析数据类(错误=偏函数(语言模型错误,码='INVALID_MODEL_CONTEXT'))
class 模型上下文:
    '一条精确提供方与模型路由的上下文容量'
    上下文窗口:int=字段(键名='contextWindow',最小值=1)

@解析数据类(错误=偏函数(语言模型错误,码='INVALID_MODEL_REASONING'))
class 推理力度信息:
    '一档推理力度的显示元数据'
    标识:str=字段(键名='id',最小长度=1)
    名称:str=字段(键名='name',最小长度=1)
    描述:str|None=字段(键名='description',默认值=None)

@解析数据类(错误=偏函数(语言模型错误,码='INVALID_MODEL_REASONING'))
class 模型推理信息:
    '一条精确路由的可选推理力度'
    力度列表:tuple[推理力度信息, ...]=字段(键名='efforts',最小长度=1)
    默认力度:str|None=字段(键名='defaultEffort',默认值=None)

    def __post_init__(自身):
        '力度标识不能重复，默认力度必须出现在力度列表里'
        见过的标识=set()
        for 力度 in 自身.力度列表:
            if 力度.标识 in 见过的标识:
                raise 语言模型错误(
                    '推理力度标识重复：'+repr(力度.标识),'INVALID_MODEL_REASONING')
            见过的标识.add(力度.标识)
        if 自身.默认力度 is not None and 自身.默认力度 not in 见过的标识:
            raise 语言模型错误(
                '默认推理力度不在力度列表中：'+repr(自身.默认力度),
                'INVALID_MODEL_REASONING')

    def 包含力度(自身,标识:str)->bool:
        '是否声明了给定标识的推理力度'
        for 力度 in 自身.力度列表:
            if 力度.标识==标识:
                return True
        return False

系统提示词更新=Literal['in-history']
工具更新=Literal['in-history','addition-only']

class 工具历史更新(TypedDict):
    '一次已折叠的开发者更新'
    messageId:str
    additions:list

class 工具历史(TypedDict):
    '自上次声明重置以来的已记录工具声明与更新身份'
    tools:list
    updates:list

@解析数据类(错误=偏函数(语言模型错误,码='INVALID_MODEL_INFO'))
class 已解析模型信息(模型描述):
    '由其拥有适配器解析的精确路由模型元数据'
    上下文:模型上下文|None=字段(键名='context',默认值=None)
    默认最大令牌:int|None=字段(键名='defaultMaxTokens',最小值=1,默认值=None)
    推理:模型推理信息|None=字段(键名='reasoning',默认值=None)
    系统提示词更新:str|None=字段(键名='systemPromptUpdate',默认值=None)
    工具更新:str|None=字段(键名='toolUpdate',默认值=None)

    def __post_init__(自身):
        '只接受契约声明的系统与工具更新模式'
        if 自身.系统提示词更新 is not None and 自身.系统提示词更新!='in-history':
            raise 语言模型错误('系统提示更新模式非法','INVALID_MODEL_INFO')
        if (自身.工具更新 is not None and 自身.工具更新!='in-history'
                and 自身.工具更新!='addition-only'):
            raise 语言模型错误('工具更新模式非法','INVALID_MODEL_INFO')

    @classmethod
    def 从原始(类,提供方:str,模型:str,解析结果:dict)->已解析模型信息:
        '校验并拆离一次适配器返回的精确模型结果'
        描述非法='description' in 解析结果 and not isinstance(解析结果['description'],str)
        if (not isinstance(解析结果.get('provider'),str)
                or 解析结果.get('provider')!=提供方
                or not isinstance(解析结果.get('id'),str)
                or 解析结果.get('id')!=模型
                or not isinstance(解析结果.get('name'),str)
                or len(解析结果.get('name') or '')==0
                or 描述非法):
            raise 语言模型错误(
                '适配器为提供方 "'+提供方+'" 模型 "'+模型+'" 返回了非法的精确模型元数据',
                'INVALID_MODEL_INFO',
            )
        上下文=解析结果.get('context') if 'context' in 解析结果 else None
        if 上下文 is not None:
            窗口=上下文.get('contextWindow')
            是整数=isinstance(窗口,(int,float)) and not isinstance(窗口,bool) and math.isfinite(窗口) and 窗口==int(窗口)
            if not 是整数 or 窗口<=0:
                raise 语言模型错误(
                    '适配器为提供方 "'+提供方+'" 模型 "'+模型+'" 返回了非法的上下文元数据',
                    'INVALID_MODEL_CONTEXT',
                )
        原始模态=解析结果['inputModalities'] if 'inputModalities' in 解析结果 else None
        输入模态=None if 原始模态 is None else tuple(原始模态)
        系统提示词更新=解析结果.get('systemPromptUpdate') if 'systemPromptUpdate' in 解析结果 else None
        if 系统提示词更新 is not None and 系统提示词更新!='in-history':
            raise 语言模型错误(
                '适配器为提供方 "'+提供方+'" 模型 "'+模型+'" 返回了非法的系统提示更新模式',
                'INVALID_MODEL_INFO',
            )
        工具更新=解析结果.get('toolUpdate') if 'toolUpdate' in 解析结果 else None
        if 工具更新 is not None and 工具更新!='in-history' and 工具更新!='addition-only':
            raise 语言模型错误(
                '适配器为提供方 "'+提供方+'" 模型 "'+模型+'" 返回了非法的工具更新模式',
                'INVALID_MODEL_INFO',
            )
        默认上限=解析结果.get('defaultMaxTokens') if 'defaultMaxTokens' in 解析结果 else None
        if 默认上限 is not None:
            if (not 是否整值数(默认上限)) or 默认上限<=0:
                raise 语言模型错误(
                    '适配器为提供方 "'+提供方+'" 模型 "'+模型+'" 返回了非法的默认 maxTokens',
                    'INVALID_MODEL_MAX_TOKENS',
                )
        上下文对象=None if 上下文 is None else 模型上下文(int(上下文['contextWindow']))
        推理=解析结果.get('reasoning') if 'reasoning' in 解析结果 else None
        推理对象=None
        if 推理 is not None:
            if len(推理['efforts'])==0:
                raise 语言模型错误(
                    '适配器为提供方 "'+提供方+'" 模型 "'+模型+'" 返回了非法的推理元数据',
                    'INVALID_MODEL_REASONING',
                )
            见过的标识=set()
            力度列表=[]
            for 力度 in 推理['efforts']:
                力度描述非法='description' in 力度 and not isinstance(力度['description'],str)
                非法=(not isinstance(力度.get('id'),str)
                    or len(力度.get('id') or '')==0
                    or not isinstance(力度.get('name'),str)
                    or len(力度.get('name') or '')==0
                    or 力度描述非法
                    or 力度.get('id') in 见过的标识)
                if 非法:
                    raise 语言模型错误(
                        '适配器为提供方 "'+提供方+'" 模型 "'+模型+'" 返回了非法或重复的推理力度元数据',
                        'INVALID_MODEL_REASONING',
                    )
                见过的标识.add(力度['id'])
                力度列表.append(推理力度信息(
                    力度['id'],
                    力度['name'],
                    力度['description'] if 'description' in 力度 else None,
                ))
            if 'defaultEffort' in 推理 and 推理['defaultEffort'] not in 见过的标识:
                raise 语言模型错误(
                    '适配器为提供方 "'+提供方+'" 模型 "'+模型+'" 返回了未知的默认推理力度',
                    'INVALID_MODEL_REASONING',
                )
            推理对象=模型推理信息(
                tuple(力度列表),
                推理['defaultEffort'] if 'defaultEffort' in 推理 else None,
            )
        return 类(
            提供方,
            模型,
            解析结果['name'],
            解析结果['description'] if 'description' in 解析结果 else None,
            输入模态,
            解析结果['intelligence'] if 解析结果.get('intelligence') is not None else None,
            解析结果['priceTier'] if 解析结果.get('priceTier') is not None else None,
            上下文对象,
            None if 默认上限 is None else int(默认上限),
            推理对象,
            系统提示词更新,
            工具更新,
        )

    def 排斥图片输入(自身)->bool:
        '模型声明了输入模态且其中不含图片模态'
        return 自身.输入模态 is not None and 图片模态 not in 自身.输入模态

class 工具模式(TypedDict):
    '发给模型的工具 JSON Schema 描述'
    name:str
    description:str
    parameters:dict
    deferLoading:NotRequired[Literal[True]]

class 生成选项(TypedDict):
    '一次已完全组装的模型请求'
    provider:str
    model:str
    messages:list
    reasoningEffort:NotRequired[str]
    system:NotRequired[str]
    tools:NotRequired[list]
    toolHistory:NotRequired[工具历史]
    temperature:NotRequired[float]
    maxTokens:NotRequired[int]
    stop:NotRequired[list]
    sessionId:NotRequired[str]
    purpose:NotRequired[Literal['compaction','session-title']]
