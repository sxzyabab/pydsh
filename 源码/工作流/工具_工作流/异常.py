'''工作流工具在边界的失败。

领域失败没有码。离开执行函数时从类型映射成已经落盘的 name 与 code。
参数不合法记 ToolArgsError，没有调用方或后台任务记 ToolContextUnavailableError，
脚本结局记 WorkflowError'''
from __future__ import annotations
from ...模型后端.llm import harness错误
from ..工作流 import (
    工作流错误,工作流参数非法,工作流脚本解析错误,工作流元数据非法,工作流提供方缺失,
)

__all__=['工作流工具错误','取工作流失败码','收成工作流失败']

#子类写在父类前面，避免参数非法把脚本解析和元数据盖住
_失败码表=(
    (工作流脚本解析错误,'SCRIPT_PARSE','WorkflowError'),
    (工作流元数据非法,'META_INVALID','WorkflowError'),
    (工作流提供方缺失,'AGENT_START','WorkflowError'),
    (工作流参数非法,'INVALID_ARGUMENT','WorkflowError'),
)


class 工作流工具错误(harness错误):
    '工作流失败在工具结果上的投影，保留 name 与 code'
    def __init__(自身,消息:str,码:str,名字:str='WorkflowError'):
        '码和名字来自领域类型，或本层判定这是参数、上下文或运行结局'
        super().__init__(消息,码)
        自身.name=名字

def 取工作流失败码(错误:object)->tuple:
    '''把工作流失败映射成工具结果里的稳定码与名字。

    未登记的类型当场 KeyError，新增失败种类必须同时决定它的线上身份'''
    for 类型,码,名字 in _失败码表:
        if isinstance(错误,类型):
            return 码,名字
    raise KeyError('没有登记工具边界的工作流失败类型：'+type(错误).__name__)

def 收成工作流失败(错误:object):
    '执行函数出口：领域失败换成工具结果能记下的框架错误'
    if isinstance(错误,工作流错误):
        码,名字=取工作流失败码(错误)
        raise 工作流工具错误(str(错误),码,名字) from 错误
    raise 错误
