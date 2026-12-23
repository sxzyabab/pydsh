'''预设注册表失败。详情是调用方传入的结构化事实，键保持 agentPreset、available、reason、sessionId。

没有读者把详情改成只读。调用方按类型分支，不读码'''
from __future__ import annotations
__all__=[
    '预设注册表错误','预设注册表失败',
    '未知预设','预设无效错误','预设已锁定错误',
]

class 预设注册表错误(Exception):
    '本包业务失败基类'

class 预设注册表失败(预设注册表错误):
    '带结构化详情的业务失败'
    def __init__(自身,消息:str,详情:dict|None=None):
        '详情给出结构化事实，键是线上已经在用的英文名'
        super().__init__(消息)
        自身.详情={} if 详情 is None else 详情

class 未知预设(预设注册表失败,LookupError):
    '名册里没有该标识'
    def __init__(自身,标识:object,可用:list):
        '可用是当前名册里的全部标识，供调用方对配置'
        super().__init__(
            '未知智能体预设: '+str(标识),
            {'agentPreset':标识,'available':可用},
        )
        自身.标识=标识
        自身.可用=可用

class 预设无效错误(预设注册表失败):
    '预设已挂载但当前不可用'

class 预设已锁定错误(预设注册表失败):
    '会话已经开始，不能再换预设'
