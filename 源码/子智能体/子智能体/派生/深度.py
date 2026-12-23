'委托深度：持久会话头是权威且单调的下限'
from __future__ import annotations

class 委托深度工具:
    '读取与校验智能体的委托深度'
    @staticmethod
    def 委托深度于(智能体:object)->int:
        '读取智能体的委托深度，缺失视为顶层深度零。持久会话头是权威且单调的：运行时 AgentOptions.subagentDepth 可以加深计数，但绝不能降低——恢复的子体带着全新选项到达，从零计数会让它像顶层一样再委托'
        选项=智能体.options
        运行时=选项['subagentDepth'] if 'subagentDepth' in 选项 else None
        if 运行时 is not None:
            if isinstance(运行时,bool) or (not isinstance(运行时,int)) or 运行时<0:
                raise TypeError('智能体 subagentDepth 必须是非负整数')
        头=智能体.session.header
        if 'delegationDepth' in 头 and 头['delegationDepth'] is not None:
            头深度=头['delegationDepth']
        else:
            头深度=0
        if 运行时 is None:
            运行时=0
        return max(头深度,运行时)

    @staticmethod
    def 断言子智能体最大深度(最大深度:int|None):
        '拒绝不能表示精确委托深度的递归上限'
        if 最大深度 is None:
            return
        if isinstance(最大深度,bool) or (not isinstance(最大深度,int)) or 最大深度<0:
            raise TypeError('子智能体 maxDepth 必须是非负整数')

