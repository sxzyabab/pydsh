from typing import Literal,NotRequired,TypedDict
from ....工具.值 import 快照json值
from ..异常 import 子智能体描述符错误

子智能体描述符版本=3
描述符公共键=('version','mode','provider','label')
一次性描述符键=set(描述符公共键)
可续运行描述符键=set(list(描述符公共键)+['agentProvider','agentModel','agentReasoningEffort','persona','toolFilter'])
工具过滤键=set(['allow','deny'])

def 是否记录(记录):
    '持久化 JSON 值是否为对象记录'
    return isinstance(记录,dict)#非空非数组对象在Python里就是dict

def 断言已知键(记录,键集,路径):
    '拒绝一份版本化记录已声明模式之外的字段'
    for 字段名 in 记录.keys():
        if 字段名 not in 键集:
            raise 子智能体描述符错误('持久化子智能体描述符 '+路径+' 含有未知字段 "'+字段名+'"')

def 可选字符串(记录,字段名):
    '从持久化描述符记录读一个可选字符串字段'
    if 字段名 not in 记录:
        return None
    字段=记录[字段名]
    if not isinstance(字段,str):
        raise 子智能体描述符错误('持久化子智能体描述符的 '+字段名+' 必须是字符串')
    return 字段

def 可选字符串数组(记录,字段名):
    '从持久化工具限制读一个可选字符串数组字段'
    if 字段名 not in 记录:
        return None
    字段=记录[字段名]
    if not isinstance(字段,list):
        raise 子智能体描述符错误('持久化子智能体描述符的 toolFilter.'+字段名+' 必须是字符串数组')
    for 元素 in 字段:
        if not isinstance(元素,str):
            raise 子智能体描述符错误('持久化子智能体描述符的 toolFilter.'+字段名+' 必须是字符串数组')
    return 字段

def 解析工具过滤(记录):
    '校验并重建持久化的工具限制'
    if not 是否记录(记录):
        raise 子智能体描述符错误('持久化子智能体描述符的 toolFilter 必须是对象')
    断言已知键(记录,工具过滤键,'toolFilter')
    允许=可选字符串数组(记录,'allow')
    拒绝=可选字符串数组(记录,'deny')
    if 允许 is None and 拒绝 is None:
        raise 子智能体描述符错误('持久化子智能体描述符的 toolFilter 必须声明 allow 和/或 deny')
    结果={}
    if 允许 is not None:
        结果['allow']=允许
    if 拒绝 is not None:
        结果['deny']=拒绝
    return 结果

def 解析子智能体描述符(记录):
    '为当前运行时校验一份持久化描述符载荷'
    if not 是否记录(记录):
        raise 子智能体描述符错误('持久化子智能体描述符的载荷必须是对象')
    版本=记录['version'] if 'version' in 记录 else None
    if not isinstance(版本,(int,float)) or isinstance(版本,bool):
        raise 子智能体描述符错误('持久化子智能体描述符的 version 必须是数字')
    #不是当前版本就无法分类，不抛
    if 版本!=子智能体描述符版本:
        return None
    模式=记录['mode'] if 'mode' in 记录 else None
    if 模式!='one-shot' and 模式!='continuable':
        raise 子智能体描述符错误('持久化子智能体描述符的 mode 必须是 "one-shot" 或 "continuable"')
    断言已知键(记录,一次性描述符键 if 模式=='one-shot' else 可续运行描述符键,'payload')
    提供方=记录['provider'] if 'provider' in 记录 else None
    if not isinstance(提供方,str):
        raise 子智能体描述符错误('持久化子智能体描述符的 provider 必须是字符串')
    #一次性只展开可选标签
    if 模式=='one-shot':
        标签=可选字符串(记录,'label')
        结果={'version':子智能体描述符版本,'mode':模式,'provider':提供方}
        if 标签 is not None:
            结果['label']=标签
        return 结果
    #可续运行补上人设、推理力度与工具过滤
    标签=记录['label'] if 'label' in 记录 else None
    if not isinstance(标签,str):
        raise 子智能体描述符错误('持久化子智能体描述符的 label 必须是字符串')
    智能体提供方=可选字符串(记录,'agentProvider')
    智能体模型=可选字符串(记录,'agentModel')
    推理力度=可选字符串(记录,'agentReasoningEffort')
    人设=可选字符串(记录,'persona')
    工具过滤=解析工具过滤(记录['toolFilter']) if 'toolFilter' in 记录 else None
    结果={'version':子智能体描述符版本,'mode':模式,'provider':提供方,'label':标签}
    if 智能体提供方 is not None:
        结果['agentProvider']=智能体提供方
    if 智能体模型 is not None:
        结果['agentModel']=智能体模型
    if 推理力度 is not None:
        结果['agentReasoningEffort']=推理力度
    if 人设 is not None:
        结果['persona']=人设
    if 工具过滤 is not None:
        结果['toolFilter']=工具过滤
    return 结果

def 快照子智能体描述符(输入):
    '在任何 Task 或提供方工作开始之前，把描述符输入校验并分离成耐久载荷——与会话日志自身强制的同一分离无损 JSON 边界。输入为 dict'
    模式=输入['mode']
    提供方=输入['provider']
    if 模式=='one-shot':
        候选={'version':子智能体描述符版本,'mode':模式,'provider':提供方}
        if 'label' in 输入 and 输入['label'] is not None:
            候选['label']=输入['label']
    else:
        标签=输入['label']
        候选={'version':子智能体描述符版本,'mode':模式,'provider':提供方,'label':标签}
        for 字段名 in ('agentProvider','agentModel','agentReasoningEffort','persona','toolFilter'):
            if 字段名 in 输入 and 输入[字段名] is not None:
                候选[字段名]=输入[字段名]
    try:
        return 快照json值(候选)
    except ValueError:
        raise 子智能体描述符错误('子智能体描述符不能无损序列化为 JSON') from None

def 还原子智能体描述符(事件列表):
    '把持久化子日志还原成受支持的描述符。第一条 subagent/descriptor 事件说了算——建立提供方恰好追加一条，因此后来的同类型事件不能改写已声明组合。事件为 dict'
    事件=None
    for 候选 in 事件列表:
        类型=候选['type'] if isinstance(候选,dict) and 'type' in 候选 else None
        if 类型=='subagent/descriptor':
            事件=候选
            break
    if 事件 is None:
        return None
    数据=事件['data'] if 'data' in 事件 else None
    return 解析子智能体描述符(数据)

class 一次性子智能体描述符(TypedDict):
    '其跑结束后不能冷恢复的有会话子智能体'
    version:int
    mode:Literal['one-shot']
    provider:str
    label:NotRequired[str]

class 可续运行子智能体描述符数据(TypedDict):
    '已声明组合支持冷恢复的有会话子智能体'
    version:int
    mode:Literal['continuable']
    provider:str
    label:str
    agentProvider:NotRequired[str]#已解析的子 agentOptions.provider
    agentModel:NotRequired[str]#已解析的子 agentOptions.model
    agentReasoningEffort:NotRequired[str]#已解析的子 agentOptions.reasoningEffort
    persona:NotRequired[str]#恢复时遮蔽部署人设的每子体人设
    toolFilter:NotRequired[object]#恢复时再应用的子工具作用域

子智能体描述符数据=一次性子智能体描述符|可续运行子智能体描述符数据

class 一次性子智能体描述符输入(TypedDict):
    '一次性子体耐久身份的输入'
    mode:Literal['one-shot']
    provider:str
    label:NotRequired[str]

class 可续运行子智能体描述符输入(TypedDict):
    '可续运行子体耐久身份与可恢复组合的输入'
    mode:Literal['continuable']
    provider:str
    label:str
    agentProvider:NotRequired[str]#请求的子 agentOptions.provider
    agentModel:NotRequired[str]#请求的子 agentOptions.model
    agentReasoningEffort:NotRequired[str]#请求的子 agentOptions.reasoningEffort
    persona:NotRequired[str]
    toolFilter:NotRequired[object]

子智能体描述符输入=一次性子智能体描述符输入|可续运行子智能体描述符输入
