'''搜索失败。按调用方的处置分类。

码只在工具结果出口出现：参数非法是 ToolArgsError，其余是 SearchError。
SEARCH_* 字符串保持原样，由这里从类型映射产生'''
from __future__ import annotations
lazy from ...模型后端.llm import harness错误

__all__=[
    '搜索工具错误','搜索参数非法','搜索模式非法','搜索输出过大','搜索失败',
    '搜索工具失败','搜索失败投影工具',
]

class 搜索工具错误(Exception):
    '搜索域失败的基类'

class 搜索参数非法(搜索工具错误,ValueError):
    '入参非法，改参数就能过'

class 搜索模式非法(搜索工具错误,ValueError):
    '模式被 ripgrep 拒绝，改模式就能过'

class 搜索输出过大(搜索工具错误):
    '原始输出超过上限，应收窄后再搜'

class 搜索失败(搜索工具错误,RuntimeError):
    '搜索命令没有跑成'

class 搜索工具失败(harness错误):
    '搜索失败在工具结果上的投影，保留 name 与 code'
    def __init__(自身,消息:str,码:str,名字:str):
        '码和名字来自领域类型'
        super().__init__(消息,码)
        自身.name=名字


class 搜索失败投影工具:
    '执行函数出口的失败分类：领域失败收成工具结果上的投影'

    @staticmethod
    def 收成搜索失败(错误:Exception):
        '''执行函数出口。未登记的类型当场 KeyError。

        参数非法与三种运行失败的线上身份不同，不能合成一个码'''
        if isinstance(错误,搜索参数非法):
            raise 搜索工具失败(str(错误),'INVALID_ARGS','ToolArgsError') from 错误
        if isinstance(错误,搜索模式非法):
            raise 搜索工具失败(str(错误),'SEARCH_INVALID_PATTERN','SearchError') from 错误
        if isinstance(错误,搜索输出过大):
            raise 搜索工具失败(str(错误),'SEARCH_RAW_OUTPUT_OVERFLOW','SearchError') from 错误
        if isinstance(错误,搜索失败):
            raise 搜索工具失败(str(错误),'SEARCH_FAILED','SearchError') from 错误
        raise KeyError('没有登记工具边界的搜索失败类型：'+type(错误).__name__)
