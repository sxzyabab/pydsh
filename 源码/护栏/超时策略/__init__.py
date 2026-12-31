'工具声明了 timeoutMs 时另计一个截止。计时器先响且调用已经返回，才把结果换成 TOOL_TIMEOUT'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...工具.超时 import 到点句柄,超时取值工具

if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行,工具结果
    from ...内核.作用域 import 作用域载体

工具超时码='TOOL_TIMEOUT'

__all__=['工具超时码','超时策略插件']

class 超时策略插件:
    '环绕 tools/execute。没有预算就原样交给下一步'
    依赖=['tools']

    def __init__(自身,上下文:上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        '挂上 tools/execute 瀑布。没有预算就原样进入下一步'
        上下文=自身.上下文
        def 执行臂(派发对象:作用域载体,执行:工具执行,下一步:可调用)->工具结果|dict:
            '有预算就计时。到点只把已经返回的结果换成超时，不往下传取消信号'
            定义:object|None=上下文.tools.获取(执行.工具名,执行.智能体)
            超时毫秒:int|float|None=定义.最长耗时 if 定义 is not None else None
            if 超时毫秒 is None:
                return 下一步()
            句柄:到点句柄=到点句柄.建立截止(超时毫秒,工具超时码)
            try:
                结果:工具结果|dict=下一步()
                if 超时取值工具.取超时原因(句柄,工具超时码) is not None:
                    消息=f'工具调用在 {超时毫秒}ms 后超时'
                    return {
                        'content':[{'type':'text','text':'错误: '+消息}],
                        'isError':True,
                        'error':{'message':消息,'info':{'name':'ToolTimeoutError','code':工具超时码}},
                    }
                return 结果
            finally:
                句柄.释放()
        上下文.监听('tools/execute',执行臂)

default=超时策略插件
