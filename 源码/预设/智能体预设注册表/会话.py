"""会话日志记录这场会话实际跑的预设。
模型可见的更换必须记入日志，重建只看 agentPreset 投影，不看会话头。
"""
from __future__ import annotations
lazy from ...会话.会话投影 import 投影定义

__all__=['智能体预设投影定义']

def 初始化预设投影(头:dict)->str|None:
    '从会话头取出创建时的预设标识，没有就是空的'
    if 'agentPreset' in 头:
        return 头['agentPreset']
    return None

def 应用预设投影(状态:str|None,事件:object)->str|None:
    '选中事件推进当前预设，其余事件保持'
    if 事件.类型=='agent-preset/selected':
        return 事件.数据['agentPreset']
    return 状态

class 预设投影校验工具:
    '校验智能体预设投影的状态只能是标识字符串或空'

    @staticmethod
    def 校验预设状态(状态:object)->str|None:
        '投影状态只能是预设标识字符串或空'
        if 状态 is None or isinstance(状态,str):
            return 状态
        raise TypeError('智能体预设投影的状态必须是字符串或空')

def 视图预设投影(状态:str|None)->str|None:
    '主机状态原样作为可见视图'
    return 状态

智能体预设投影定义=投影定义(
    'agentPreset',1,预设投影校验工具.校验预设状态,初始化预设投影,应用预设投影,视图预设投影,预设投影校验工具.校验预设状态,
)
