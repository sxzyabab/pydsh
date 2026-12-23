'后台工作流的进度镜像。引擎事件写进所属任务的输出环'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..工作流 import 工作流运行身份,工作流智能体信息,工作流智能体结束信息

class 工作流记录镜像:
    '按运行号把阶段、日志和成员起止写到任务环'
    def __init__(自身,上下文:上下文):
        '订上四条进度事件'
        自身.活跃={}
        上下文.监听('workflow/phase',自身._阶段)
        上下文.监听('workflow/log',自身._日志)
        上下文.监听('workflow/agent-start',自身._智能体开始)
        上下文.监听('workflow/agent-end',自身._智能体结束)

    def _任务(自身,信息:工作流运行身份)->object|None:
        '没有登记的运行不写'
        return 自身.活跃[信息.标识] if 信息.标识 in 自身.活跃 else None

    def _阶段(自身,信息:工作流运行身份,标题:object,*其余:object):
        '阶段标题同时当进度和一行日志'
        任务=自身._任务(信息)
        if 任务 is None:
            return
        任务.更新进度(标题)
        任务.追加('▸ '+str(标题)+'\n',{'channel':'log'})

    def _日志(自身,信息:工作流运行身份,消息:object,*其余:object):
        '引擎日志进 log 通道'
        任务=自身._任务(信息)
        if 任务 is None:
            return
        任务.追加(str(消息)+'\n',{'channel':'log'})

    def _智能体开始(自身,信息:工作流运行身份,智能体:工作流智能体信息,*其余:object):
        '成员开始的一行叙述'
        任务=自身._任务(信息)
        if 任务 is None:
            return
        任务.追加('agent #'+str(智能体.序号)+' '+str(智能体.标签)+' started\n',{'channel':'log'})

    def _智能体结束(自身,信息:工作流运行身份,智能体:工作流智能体结束信息,*其余:object):
        '成员结束的一行叙述'
        任务=自身._任务(信息)
        if 任务 is None:
            return
        任务.追加('agent #'+str(智能体.序号)+' '+str(智能体.结局)+'\n',{'channel':'log'})

    def 开始(自身,运行号:str,任务:object):
        '把一次后台运行接到任务环'
        自身.活跃[运行号]=任务

    def 停止(自身,运行号:str):
        '停止路由。再调一次也无事'
        自身.活跃.pop(运行号,None)

__all__=['工作流记录镜像']
