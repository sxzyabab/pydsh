'循环、会话日志与插件共用的规范、提供方中立消息与流式词表'
from dataclasses import dataclass as 数据类
from typing import Literal,NotRequired,TypedDict

__all__=(
    '语言模型失败',
    '文本块','推理块','图片块','文件块','工具调用块','工具追加块','工具移除块',
    '用户消息来源','模型消息来源','工具消息来源','系统提示词消息来源','消息来源',
    '消息','用户消息','助手消息','系统消息','开发者消息','工具结果消息','请求用户输入',
    '文本模态','图片模态','模型模态',
    '正常停止','工具调用停止','达到令牌上限',
    '令牌用量','图片请求价格','提供方简介','可配置提供方','本地认证',
    '模型发现请求','发现到的模型','模型信息','模型徽章','模型上下文',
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
    isError:NotRequired[bool]

class 请求用户输入(TypedDict):
    '一次请求的用户输入。没有持久会话身份或来源'
    role:Literal['user']
    content:list

文本模态='text'
图片模态='image'
模型模态=(文本模态,图片模态)

正常停止={'kind':'stop'}
工具调用停止={'kind':'tool-calls'}
达到令牌上限={'kind':'max-tokens'}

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

模型徽章语气=Literal['neutral','info','success','warning']

class 模型徽章(TypedDict):
    '选择器上模型名旁边的短标签。text 是一句文案，或按语言代码分的译文'
    text:str|dict
    tone:模型徽章语气

class 模型信息(TypedDict):
    '适配器发现的一个模型。目录成员资格是建议性的'
    provider:str
    id:str
    name:str
    description:NotRequired[str]
    inputModalities:NotRequired[list]
    badge:NotRequired[模型徽章]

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

@数据类(frozen=True)
class 模型上下文:
    '一条精确提供方与模型路由的上下文容量'
    上下文窗口:int

@数据类(frozen=True)
class 推理力度信息:
    '一档推理力度的显示元数据'
    标识:str
    名称:str
    描述:str|None=None

@数据类(frozen=True)
class 模型推理信息:
    '一条精确路由的可选推理力度'
    力度列表:tuple
    默认力度:str|None=None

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

@数据类(frozen=True)
class 已解析模型信息:
    '由其拥有适配器解析的精确路由模型元数据'
    提供方:str
    标识:str
    名称:str
    描述:str|None=None
    输入模态:tuple|None=None
    上下文:模型上下文|None=None
    默认最大令牌:int|None=None
    推理:模型推理信息|None=None
    系统提示词更新:str|None=None
    工具更新:str|None=None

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
