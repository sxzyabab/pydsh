'关闭请求与保存选择各自只有一个主人，开关与对话框都读这里'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...团队.智能体团队 import 团队错误
lazy from .异常 import 智能体团队界面错误
lazy from .槽位 import 请求变了
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['关闭请求源','团队切换器']


class 关闭请求源:
    '此刻要确认关闭的那一场。同一时刻至多一条'
    def __init__(自身,上下文:上下文):
        '记下广播用的那棵树'
        自身.上下文=上下文
        自身.请求=None

    def 读(自身)->object:
        '当前请求。没有就是 None'
        return 自身.请求

    def 设置(自身,请求:object):
        '换一条请求并通知开关与对话框'
        自身.请求=请求
        自身.上下文.广播(请求变了)

    def 清(自身,会话标识:object):
        '只清这一场的请求，别场的请求留着'
        请求=自身.请求
        if not isinstance(请求,dict) or 请求.get('sessionId')!=会话标识:
            return
        自身.请求=None
        自身.上下文.广播(请求变了)


class 团队切换器:
    '把 Team 选择直接写进本进程的团队服务，不经线路'
    def __init__(自身,上下文:上下文):
        '记下服务所在的那棵树'
        自身.上下文=上下文

    def 切换(自身,会话标识:object,启用:bool):
        '保存选择。没有在线智能体或团队拒绝时都抛本包错误，说明可直接显示'
        智能体=自身.上下文.agents.获取(会话标识)
        if 智能体 is None:
            raise 智能体团队界面错误(
                '这一场会话没有在线的智能体，无法切换智能体团队协作')
        try:
            自身.上下文.agentTeams.设置启用(智能体,启用)
        except 团队错误 as 错误:
            raise 智能体团队界面错误(str(错误)) from 错误
