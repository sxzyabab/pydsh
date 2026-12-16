'钩子方言和匹配模式方言都是 claude-code 或 codex。命令钩子是要执行的命令。匹配组把匹配器和命令钩子放在一起。钩子输出是解码后、不看方言的结果'
钩子方言=('claude-code','codex')
钩子方言类型=str
匹配模式方言=('claude-code','codex')
匹配模式类型=str

#会话事件图并入说明（Python 侧无 declare module；权威载荷字段如下）：
# hook/invoked: turn, point, dialect, matcher?, handlerId
# hook/result: turn, point, handlerId, decision, exitCode?, stderrSummary?, durationMs

命令钩子=dict#键是 command，可选 timeoutSec
匹配组=dict#键是可选 matcher 与 hooks
钩子输出=dict

from .异常 import 钩子协议错误
