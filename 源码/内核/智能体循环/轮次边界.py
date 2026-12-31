'轮次边界投影：从事件折叠出当前打开的回合与最后一步'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...会话.会话投影 import 投影定义
if 仅类型检查:
    from ..会话 import 会话事件

__all__=['轮次边界投影']

class 轮次边界投影:
    '从会话事件折叠当前打开的回合与最后一步，并提供投影定义'

    @staticmethod
    def 初态(请求头:object=None)->dict:
        '空日志的轮次边界状态'
        return {'openTurnStartSeq':None,'lastStepStartSeq':None,'lastStepBoundary':None,'lastTurn':0}

    @staticmethod
    def 应用(状态:dict,事件:会话事件)->dict:
        '按轮次与步骤边界事件折叠状态；无关事件返回同一引用'
        类型=事件.类型
        if 类型=='turn/start':
            下一=dict(状态)
            下一['openTurnStartSeq']=事件.序号
            下一['lastTurn']=事件.数据['turn']
            return 下一
        if 类型=='turn/end':
            下一=dict(状态)
            下一['openTurnStartSeq']=None
            return 下一
        if 类型=='step/start':
            下一=dict(状态)
            下一['lastStepStartSeq']=事件.序号
            下一['lastStepBoundary']={'kind':'start','seq':事件.序号}
            return 下一
        if 类型=='step/end':
            下一=dict(状态)
            下一['lastStepBoundary']={'kind':'end','seq':事件.序号}
            return 下一
        return 状态

轮次边界投影.定义=投影定义(
    'turnBoundary',2,None,轮次边界投影.初态,轮次边界投影.应用,
)
