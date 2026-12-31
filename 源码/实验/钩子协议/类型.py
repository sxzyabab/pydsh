'钩子方言和匹配模式方言都是 claude-code 或 codex。命令钩子是要执行的命令。匹配组把匹配器和命令钩子放在一起。钩子输出是解码后、不看方言的结果'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

钩子方言=('claude-code','codex')
钩子方言类型=str
匹配模式方言=('claude-code','codex')
匹配模式类型=str

#会话事件图并入说明（Python 侧无 declare module；权威载荷字段如下）：
# hook/invoked: turn, point, dialect, matcher?, handlerId
# hook/result: turn, point, handlerId, decision, exitCode?, stderrSummary?, durationMs

@数据类(frozen=True)
class 命令钩子:
    '一条要执行的命令钩子'
    命令:str
    超时秒:float|None=None

@数据类(frozen=True)
class 匹配组:
    '一组共用匹配器的命令钩子'
    钩子:tuple
    匹配器:str|None=None

@数据类(frozen=True)
class 钩子输出:
    '解码后、不看方言的钩子结果'
    退出码:int|None
    标准错误:str
    标准输出:str
    判定:str|None=None
    原因:str|None=None
    继续:bool|None=None
    停止原因:str|None=None
    系统消息:str|None=None
    钩子事件名:str|None=None
    附加上下文:str|None=None
    更新输入:dict|None=None#updatedInput 仍是钩子 stdout 的 JSON 对象

    @classmethod
    def 从原始(类,原始:dict)->钩子输出:
        '从解码过程里的线协议字典收成对象'
        return 类(
            原始['exitCode'] if 'exitCode' in 原始 else None,
            原始['stderr'] if 'stderr' in 原始 else '',
            原始['stdout'] if 'stdout' in 原始 else '',
            原始['decision'] if 'decision' in 原始 else None,
            原始['reason'] if 'reason' in 原始 else None,
            原始['continue'] if 'continue' in 原始 else None,
            原始['stopReason'] if 'stopReason' in 原始 else None,
            原始['systemMessage'] if 'systemMessage' in 原始 else None,
            原始['hookEventName'] if 'hookEventName' in 原始 else None,
            原始['additionalContext'] if 'additionalContext' in 原始 else None,
            原始['updatedInput'] if 'updatedInput' in 原始 else None,
        )

@数据类(frozen=True)
class 运行选项:
    '一次钩子执行的配置。载荷是方言 JSON'
    载荷:dict
    默认超时毫秒:int
    末尾换行:bool
    期望事件名:str
    工作目录:str|None=None
    环境:dict|None=None

@数据类(frozen=True)
class 运行结果:
    '一次钩子执行的解码输出与墙钟毫秒'
    输出:钩子输出
    时长毫秒:int

@数据类(frozen=True)
class 合并结果:
    '同一钩子点折合后的判定'
    判定:str
    停止:bool
    附加上下文:tuple
    系统消息:tuple
    原因:str|None=None
    停止原因:str|None=None

@数据类(frozen=True)
class 钩子调用:
    '写入 hook/invoked 的一次调用'
    轮次:int
    钩子点:str
    方言:str
    处理器标识:str
    匹配器:str|None=None

@数据类(frozen=True)
class 钩子结果记录:
    '写入 hook/result 的一次结果'
    轮次:int
    钩子点:str
    处理器标识:str
    输出:钩子输出
    标准错误摘要最大字节:int
    时长毫秒:int

lazy from .异常 import 钩子协议错误
