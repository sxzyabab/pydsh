'侧边聊天的失败。说明是中文，代码字段沿用线上的分节写法'
from __future__ import annotations
__all__=[
    '侧边聊天错误',
    '侧边会话不可分叉错误',
    '侧边会话未找到错误',
    '侧边会话来源不允许错误',
    '侧边会话挂接失败错误',
]


class 侧边聊天错误(Exception):
    '本包的异常基类。代码是给界面分类用的线上串'
    def __init__(自身,消息:str,代码:str='gateway/internal',详情:dict|None=None,原因:object=None):
        '详情只放跨线字段'
        super().__init__(消息)
        自身.代码=代码
        自身.详情={} if 详情 is None else 详情
        if 原因 is not None:
            自身.__cause__=原因


class 侧边会话不可分叉错误(侧边聊天错误):
    '来源没有已开始的回合，切不出可继承的前缀'
    def __init__(自身,消息:str,代码:str='session/fork-unavailable',详情:dict|None=None):
        '分叉不可用是业务拒绝，不是内部错误'
        super().__init__(消息,代码,详情)


class 侧边会话未找到错误(侧边聊天错误):
    '会话已经不在持久化里'
    def __init__(自身,消息:str,详情:dict|None=None):
        '未找到只带会话标识'
        super().__init__(消息,'session/not-found',详情)


class 侧边会话来源不允许错误(侧边聊天错误):
    '子智能体与侧边会话都不能再开侧边会话'
    def __init__(自身,消息:str):
        '来源被拒绝属于请求非法'
        super().__init__(消息,'gateway/bad-request')


class 侧边会话挂接失败错误(侧边聊天错误):
    '子会话已经建好，但挂不进来源的工作区'
    def __init__(自身,子标识:str,工作区标识:str,原因:object=None):
        '把两个标识写进详情，界面据此还能打开这个子会话'
        super().__init__(
            '侧边会话已创建，但无法挂接到工作区“'+str(工作区标识)+'”',
            'session/workspace-attach-failed',
            {'sessionId':子标识,'workspaceId':工作区标识},
            原因,
        )
