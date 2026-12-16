'工具声明了 timeoutMs 时另计一个截止。计时器先响且调用已经返回，才把结果换成 TOOL_TIMEOUT'
from ...工具.超时 import 截止,取超时

工具超时码='TOOL_TIMEOUT'

__all__=['工具超时码','超时策略插件']

def 工具超时结果(超时毫秒):
    '模型看见的超时结果。code 与截止分类码相同，重试可以按它路由'
    消息=f'工具调用在 {超时毫秒}ms 后超时'
    return {
        'content':[{'type':'text','text':'错误: '+消息}],
        'isError':True,
        'error':{'message':消息,'info':{'name':'ToolTimeoutError','code':工具超时码}},
    }

class 超时策略插件:
    '环绕 tools/execute。没有预算就原样交给下一步'
    依赖=['tools']

    def __init__(自身,上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        上下文=自身.上下文
        def 执行臂(派发对象,执行,下一步):
            '有预算就计时。到点只把已经返回的结果换成超时，不往下传取消信号'
            定义=上下文.tools.获取(执行.工具名,执行.智能体)
            超时毫秒=定义.最长耗时 if 定义 is not None else None
            if 超时毫秒 is None:
                return 下一步()
            句柄=截止(超时毫秒,工具超时码)
            try:
                结果=下一步()
                if 取超时(句柄,工具超时码) is not None:
                    return 工具超时结果(超时毫秒)
                return 结果
            finally:
                句柄.释放()
        上下文.监听('tools/execute',执行臂)

default=超时策略插件
