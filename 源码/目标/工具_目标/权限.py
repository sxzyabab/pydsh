'目标工具执行时的权限。根智能体上的人类消息，或精确对上的当前目标轮次'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...模型后端.llm import harness错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话事件
    from ...内核.工具 import 工具执行
    from ..目标 import 目标视图

class 已认证执行:
    '通过驱动器边界的调用方，以及它当前打开的回合'
    def __init__(自身,智能体:object,起点:会话事件,事件列表:object):
        自身.智能体=智能体
        自身.起点=起点
        自身.事件列表=事件列表

class 完成许可:
    '完成或阻塞允许的原因。种类是 direct-human 或 goal-round'
    def __init__(自身,种类:str,目标:目标视图|None=None):
        自身.种类=种类
        自身.目标=目标

class 目标权限工具:
    '确认目标工具调用方身份，并判断人类回合或当前目标轮次'

    @staticmethod
    def 拒绝(消息:str,码:str='GOAL_TOOL_AUTHORITY_REQUIRED'):
        '抛出带稳定分类码的工具策略失败。码给机器路由，消息给模型看'
        raise harness错误(消息,码)

    @staticmethod
    def 目标工具执行(上下文:上下文,执行元数据:工具执行)->已认证执行:
        '确认调用方就是当前驱动器里的那个在线智能体，并附上打开的回合'
        智能体=执行元数据.智能体
        if 智能体 is None:
            目标权限工具.拒绝('goal tools require a calling agent','GOAL_TOOL_AGENT_REQUIRED')
        是这份在线=上下文.agents.获取(智能体.id) is 智能体 and 智能体.状态=='running'
        是当前发起方=上下文.agents.当前发起方() is 智能体
        if not 是这份在线 or not 是当前发起方:
            目标权限工具.拒绝('目标工具需要其活动驱动里那个仍在活动的精确调用方智能体','GOAL_TOOL_DRIVER_REQUIRED')
        事件列表=智能体.session.events
        下标=len(事件列表)-1
        起点=None
        其后=None
        while 下标>=0:
            边界=事件列表[下标]
            种类=边界.类型
            if 种类=='turn/end':
                目标权限工具.拒绝('目标工具需要一个打开的模型回合','GOAL_TOOL_DRIVER_REQUIRED')
            if 种类=='turn/start':
                起点=边界
                其后=事件列表[下标+1:]
                break
            下标-=1
        if 起点 is None:
            目标权限工具.拒绝('目标工具需要一个打开的模型回合','GOAL_TOOL_DRIVER_REQUIRED')
        return 已认证执行(智能体,起点,其后)

    @staticmethod
    def 有直接人类输入(上下文:上下文,执行:已认证执行)->bool:
        '根智能体的打开回合里是否有来源为 user 的消息。没有来源的消息不算'
        if 执行.智能体 not in 上下文.agents.诸根():
            return False
        for 事件 in 执行.事件列表:
            if 事件.类型!='user/message':
                continue
            来源=事件.数据['source'] if 'source' in 事件.数据 else None
            if 来源 is not None and 来源['kind']=='user':
                return True
        return False

    @staticmethod
    def 要求直接人类(上下文:上下文,执行:已认证执行):
        '创建、编辑、暂停、恢复必须来自根智能体上的人类消息'
        if 目标权限工具.有直接人类输入(上下文,执行):
            return
        目标权限工具.拒绝('此目标操作需要顶层智能体上的直接人类回合')
