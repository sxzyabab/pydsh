from __future__ import annotations
from ...模型后端.llm import harness错误 as 框架错误
#.name 保持上游线协议类名，供跨语言对照

class 工具错误(框架错误):
    '内核工具包的异常基类'
    def __init__(自身,消息:str,码:str='TOOL_ERROR'):
        '用消息构造'
        super().__init__(消息,码)
        自身.name='ToolError'

class 工具未找到错误(框架错误):
    '模型请求未注册工具时抛出'
    def __init__(自身,工具名:str,可达路径:str|None=None):
        '用名字与可选替代路径构造'
        if 可达路径 is None:
            消息='未知工具 "'+工具名+'"'
        else:
            消息='未知工具 "'+工具名+'": '+可达路径
        super().__init__(消息,'UNKNOWN_TOOL')
        自身.name='ToolNotFoundError'

class 工具输出错误(框架错误):
    '工具函数体或后策略值违反其声明输出时抛出'
    def __init__(自身,工具名:str,违规列表:list):
        '用违规构造；公开属性仅 违规列表'
        super().__init__('工具 "'+工具名+'" 返回了非法输出: '+'; '.join(违规列表),'INVALID_TOOL_OUTPUT')
        自身.name='ToolOutputError'
        自身.违规列表=违规列表

class 代码模式错误(Exception):
    '内核工具代码模式包的异常基类'

class 代码运行失败错误(框架错误):
    '程序运行本身失败时由 run_code 抛出'
    def __init__(自身,消息:str):
        '用失败消息构造'
        super().__init__(消息,'CODE_RUN_FAILED')
        自身.name='CodeRunFailedError'

class json模式错误(框架错误):
    '原始模式落在受强制子集之外时抛出'
    def __init__(自身,违规列表:list):
        '用违规列表拼出不支持模式消息；公开属性仅 违规列表'
        super().__init__('不支持的 JSON 模式：'+'; '.join(违规列表),'UNSUPPORTED_SCHEMA')
        自身.name='JsonSchemaError'
        自身.违规列表=违规列表

class python类型渲染错误(Exception):
    '内核工具类型渲染包的异常基类'

class ts类型渲染错误(Exception):
    '内核工具 TypeScript 类型渲染包的异常基类'

class 工具参数错误(框架错误):
    '带类型工具上模型生成的非法参数'
    def __init__(自身,违规列表:list):
        '用违规列表构造；公开属性仅 违规列表'
        super().__init__('invalid arguments: '+'; '.join(违规列表),'INVALID_ARGS')
        自身.name='ToolArgsError'
        自身.违规列表=违规列表

class 执行器不可用错误(框架错误):
    '所选执行器缺失或已卸下；不得改落到另一个执行器'
    def __init__(自身):
        '用稳定错误码构造'
        super().__init__('所选工具执行器不可用。请先在这个组合里装上执行器，再运行智能体。','TOOL_EXECUTOR_UNAVAILABLE')
        自身.name='ToolExecutorUnavailableError'
