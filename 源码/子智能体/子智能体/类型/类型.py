from typing import Literal,NotRequired,TypedDict

子智能体运行标识品牌='SubagentRunId'
子智能体停止原因映射=TypedDict('子智能体停止原因映射',{#键含 max-tokens，故用函数式；后端可加变体
    'completed':Literal['completed'],
    'aborted':Literal['aborted'],
    'error':Literal['error'],
    'max-tokens':Literal['max-tokens'],
    'refusal':Literal['refusal'],
})
子智能体停止原因=Literal['completed','aborted','error','max-tokens','refusal']

def 子智能体运行标识(标识):
    '把字符串打成 SubagentRunId。仅供服务铸造；消费方从不自己造键'
    return 标识

class 子智能体运行信息(TypedDict):
    'subagent/start 携带的只观察身份'
    runId:str
    provider:str
    id:str
    local:bool

class 子智能体激活规格(TypedDict):
    '启动一次受管理执行'
    provider:str
    label:str
    childId:NotRequired[str]
    request:dict
    signal:object#上游 AbortSignal
    delivery:Literal['parent','caller']

class 子智能体激活(TypedDict):
    '一次受管理执行'
    childId:str
    messageId:NotRequired[str]
    result:object#上游 Promise
    dispose:object

class 子智能体打断权威用户(TypedDict):
    '人类客户端给出的耐久直接父'
    kind:Literal['user']
    parentSessionId:str

class 子智能体打断权威祖先(TypedDict):
    '谱系必须包含调用方的精确活智能体'
    kind:Literal['ancestor']
    agent:object#上游 Agent

子智能体打断权威=子智能体打断权威用户|子智能体打断权威祖先

class 子智能体运行结束信息(TypedDict):
    'subagent/end 携带，用 runId 配一份跑信息'
    runId:str
    provider:str
    id:str
    local:bool
    stopReason:str
    lastAssistantMessage:NotRequired[list]#基础设施拒绝或未产出时缺席

class 子智能体能力(TypedDict):
    '委托 start 前要检查的启动能力'
    agentOptions:bool
    outputSchema:bool
    depthLimit:bool
    toolFilter:bool
    persona:bool

class 子智能体启动请求(TypedDict):
    '交给后端的任务与可选能力'
    cwd:NotRequired[str]
    label:NotRequired[str]
    prompt:list
    parent:object#上游 Agent
    signal:object#上游 AbortSignal
    agentOptions:NotRequired[object]
    outputSchema:NotRequired[object]
    maxDepth:NotRequired[int]
    toolFilter:NotRequired[object]
    persona:NotRequired[str]

class 已解析子智能体启动请求(子智能体启动请求):
    '启动前已选定绝对目录'
    cwd:str

class 可续运行创建请求(TypedDict):
    '第一次激活时向提供方要的创建数据'
    cwd:str
    sessionId:str
    parent:object#上游 Agent
    signal:object#上游 AbortSignal

class 可续运行创建规格(TypedDict):
    '提供方分离的创建数据，不是能力'
    seed:NotRequired[list]

class 子智能体发送消息选项(TypedDict):
    '取消只持续到收件箱接受'
    signal:object#上游 AbortSignal

class 子智能体结果(TypedDict):
    'SubagentRun.result 决议的终态'
    output:list
    structured:NotRequired[object]
    diagnostic:NotRequired[str]#最多 4096 个 UTF-8 字节
    stopReason:子智能体停止原因

class 子智能体运行:
    'id/result 为线协议键；result 上游是 Promise'
    id=None
    result=None

    def 销毁(自身):
        '取消剩余工作、达到子体静止并释放资源。幂等'
        raise NotImplementedError('子智能体运行.销毁')#由提供方实现

class 子智能体提供方:
    '登记名是 provider.name；入口为启动与准备可续运行'
    名称=None
    能力=None
    继承父上下文=None

    def 启动(自身,请求):
        '建立一次性子体并在发布后返回其句柄'
        raise NotImplementedError('子智能体提供方.启动')#由提供方实现

    def 准备可续运行(自身,请求):
        '可选可续运行创建能力；方法存在即能力。缺省实现表示不支持'
        raise NotImplementedError('子智能体提供方.准备可续运行')

# 事件声明（仅文档；由服务经生命周期发射器派发）：
# subagent/provider-added(provider) @mode emit：提供方在注册表中变为可解析。
# subagent/provider-removed(name) @mode emit：提供方离开注册表；已接受的跑仍由持有者拥有。
# subagent/start(info) @mode emit：提供方建立了已发布子体；与 subagent/end 成对；作用域过滤按委托父载体。
# subagent/end(info) @mode emit：已发布子体结算；作用域过滤使用与 start 相同的委托父载体。
