'子智能体对外契约：提供方接口、激活规格与生命周期载荷。进程内只传这些对象'
from __future__ import annotations
from dataclasses import dataclass as 数据类

__all__=[
    '子智能体停止原因',
    '子智能体运行信息','子智能体运行结束信息',
    '子智能体激活规格','子智能体激活回执',
    '子智能体能力','子智能体启动请求','已解析子智能体启动请求',
    '可续运行创建请求','可续运行创建规格',
    '子智能体结果','子智能体运行','子智能体提供方',
]

子智能体停止原因=('completed','aborted','error','max-tokens','refusal')


@数据类(frozen=True)
class 子智能体运行信息:
    'subagent/start 携带的只观察身份'
    运行标识:str
    提供方:str
    标识:str
    本地:bool

    def 转字典(自身)->dict:
        '写成事件载荷。线路键只在这里出现'
        return {
            'runId':自身.运行标识,'provider':自身.提供方,
            'id':自身.标识,'local':自身.本地,
        }


@数据类(frozen=True)
class 子智能体运行结束信息:
    'subagent/end 携带，用运行标识配一份跑信息'
    运行标识:str
    提供方:str
    标识:str
    本地:bool
    停止原因:str
    最后助手消息:tuple|None=None

    def 转字典(自身)->dict:
        '写成事件载荷。没有最后助手消息时省略该键'
        结果={
            'runId':自身.运行标识,'provider':自身.提供方,
            'id':自身.标识,'local':自身.本地,'stopReason':自身.停止原因,
        }
        if 自身.最后助手消息 is not None:
            结果['lastAssistantMessage']=list(自身.最后助手消息)
        return 结果


@数据类(frozen=True)
class 子智能体能力:
    '委托 start 前要检查的启动能力'
    智能体选项:bool
    输出模式:bool
    深度上限:bool
    工具过滤:bool
    人设:bool


@数据类(frozen=True)
class 子智能体启动请求:
    '交给后端的任务与可选能力'
    提示:tuple
    父智能体:object
    工作目录:str|None=None
    标签:str|None=None
    信号:object=None
    智能体选项:object=None
    输出模式:object=None
    最大深度:int|None=None
    工具过滤:object=None
    人设:str|None=None

    def 带目录与标签(自身,工作目录:str,标签:str)->子智能体启动请求:
        '外部启动前补上已解析目录与展示标签'
        return 子智能体启动请求(
            自身.提示,自身.父智能体,工作目录,标签,自身.信号,
            自身.智能体选项,自身.输出模式,自身.最大深度,自身.工具过滤,自身.人设,
        )


@数据类(frozen=True)
class 已解析子智能体启动请求:
    '启动前已选定绝对目录'
    提示:tuple
    父智能体:object
    工作目录:str
    标签:str|None=None
    信号:object=None
    智能体选项:object=None
    输出模式:object=None
    最大深度:int|None=None
    工具过滤:object=None
    人设:str|None=None


@数据类(frozen=True)
class 可续运行创建请求:
    '第一次激活时向提供方要的创建数据'
    工作目录:str
    会话标识:str
    父智能体:object
    信号:object=None


@数据类(frozen=True)
class 可续运行创建规格:
    '提供方分离的创建数据，不是能力'
    种子:tuple|None=None


@数据类(frozen=True)
class 子智能体结果:
    '一次跑决议的终态'
    输出:tuple
    停止原因:str
    结构化:object=None
    诊断:str|None=None

    def 转字典(自身)->dict:
        '写成结果载荷。缺席的可选字段省略'
        结果={'output':list(自身.输出),'stopReason':自身.停止原因}
        if 自身.结构化 is not None:
            结果['structured']=自身.结构化
        if 自身.诊断 is not None:
            结果['diagnostic']=自身.诊断
        return 结果

    @classmethod
    def 从原始(类,数据:dict)->子智能体结果:
        '从结果字典读出终态。只在提供方或门闩边界用'
        if type(数据) is not dict:
            raise TypeError('子智能体结果必须是对象')
        输出=tuple(数据['output']) if 'output' in 数据 and 数据['output'] is not None else ()
        停止原因=数据['stopReason'] if 'stopReason' in 数据 else 'error'
        结构化=数据['structured'] if 'structured' in 数据 else None
        诊断=数据['diagnostic'] if 'diagnostic' in 数据 else None
        return 类(输出,停止原因,结构化,诊断)


@数据类(frozen=True)
class 子智能体激活规格:
    '启动一次受管理执行'
    提供方:str
    标签:str
    请求:子智能体启动请求
    投递:str
    子标识:str|None=None
    名字:str|None=None

    @classmethod
    def 从原始(类,规格:dict)->子智能体激活规格:
        '边界转换：调用方交来的规格字典只在这里读一次键'
        if type(规格) is not dict:
            raise TypeError('子智能体激活规格必须是对象')
        请求数据=规格['request']
        if type(请求数据) is not dict:
            raise TypeError('子智能体启动请求必须是对象')
        请求=子智能体启动请求(
            tuple(请求数据['prompt']),
            请求数据['parent'],
            请求数据['cwd'] if 'cwd' in 请求数据 else None,
            请求数据['label'] if 'label' in 请求数据 else None,
            请求数据['signal'] if 'signal' in 请求数据 else None,
            请求数据['agentOptions'] if 'agentOptions' in 请求数据 else None,
            请求数据['outputSchema'] if 'outputSchema' in 请求数据 else None,
            请求数据['maxDepth'] if 'maxDepth' in 请求数据 else None,
            请求数据['toolFilter'] if 'toolFilter' in 请求数据 else None,
            请求数据['persona'] if 'persona' in 请求数据 else None,
        )
        return 类(
            规格['provider'],规格['label'],请求,规格['delivery'],
            规格['childId'] if 'childId' in 规格 else None,
            规格['name'] if 'name' in 规格 else None,
        )


@数据类(frozen=True)
class 子智能体激活回执:
    '一次受管理执行的回执'
    子标识:str
    结果:object
    拆除:object
    消息标识:str|None=None


class 子智能体运行:
    '提供方实现的跑句柄。拆除入口仅 销毁'
    标识=None
    结果=None

    def 销毁(自身):
        '取消剩余工作、达到子体静止并释放资源。幂等'
        raise NotImplementedError('子智能体运行.销毁')


class 子智能体提供方:
    '具名传输实现。入口为启动与准备可续运行'
    名称=None
    能力=None
    继承父上下文=None

    def 启动(自身,请求:子智能体启动请求):
        '建立一次性子体并在发布后返回其句柄'
        raise NotImplementedError('子智能体提供方.启动')

    def 准备可续运行(自身,请求:可续运行创建请求):
        '可选可续运行创建能力；方法存在即能力。缺省实现表示不支持'
        raise NotImplementedError('子智能体提供方.准备可续运行')
