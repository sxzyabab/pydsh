'兼容 AGENTS.md 的工作区指令加载器'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import (
    异常,
    摘要,
    文件,
    状态,
    渲染,
    配置,
)
lazy from .配置 import 智能体命令配置,运行时配置记录
lazy from .异常 import 智能体命令错误
lazy from .状态 import (
    基线组装器,
    文件触及,
    步骤触及暂存,
    收件箱同步工具,
    指令消息工具,
)
lazy from .渲染 import 渲染工作区上下文
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件
    from ...内核.作用域 import 作用域载体
    from ...内核.工具 import 工具执行
    from .状态 import 文件触及 as 文件触及类型

包名='@deepseek-ai/dsh-agent-instructions'

__all__=['包名','智能体命令插件','智能体命令配置','运行时配置记录','渲染工作区上下文','渲染']


class 智能体命令插件:
    '组装基线、调和增量，并把期望上下文同步进收件箱'
    依赖=['sessionProjections','workingDirectory']#fs 仍按可选服务读取
    Config=智能体命令配置

    def __init__(自身,上下文:上下文,配置值:智能体命令配置):
        '记下上下文与已校验配置，准备执行触及表'
        自身.上下文=上下文
        自身.配置值=配置值
        自身.执行触及={}
        自身.组装器=基线组装器(上下文,运行时配置记录(配置值))

    def 初始化(自身):
        '登记拆除器与四个事件监听'
        上下文=自身.上下文
        上下文.副作用(自身.投影生命周期,'agent-instructions.projectionLifecycle')
        上下文.监听('session/event',自身.会话事件)
        上下文.监听('session/disposed',自身.会话拆除)
        上下文.监听('agent/pre-step',自身.预步骤)
        上下文.监听('tools/result',自身.工具结果)

    def 投影生命周期(自身)->可调用:
        '丢掉未完成的触及，不打断已经在读的指令'
        return 自身.执行触及.clear

    def 组装并同步(自身,智能体:object,已声明:tuple,触及路径列表:tuple=()):
        '组装一轮期望上下文并同步收件箱'
        待处理=收件箱同步工具.待处理列表(智能体)
        期望=自身.组装器.组装(智能体,None,已声明,待处理,触及路径列表)
        收件箱同步工具.同步(智能体,已声明,期望)

    def 排队投影(自身,智能体:object,触及路径:str):
        '立刻跑一次投影；失败只记警告'
        try:
            自身.组装并同步(智能体,(),(触及路径,))
        except Exception as 错误:
            自身.上下文.日志.警告('工作区指令刷新失败：%o',错误)

    def 步骤已打开(自身,会话:会话)->bool:
        '打开回合内，最近步骤边界必须是开始，且落在该回合起点之后'
        边界=自身.上下文.sessionProjections.状态(会话,'turnBoundary')
        if 边界 is None:
            raise 智能体命令错误('工作区指令需要 turnBoundary 会话投影')
        步骤边界=边界['lastStepBoundary'] if 'lastStepBoundary' in 边界 else None
        return 边界['openTurnStartSeq'] is not None and isinstance(步骤边界,dict) and 步骤边界['kind']=='start' and 步骤边界['seq']>边界['openTurnStartSeq']

    def 投影触及(自身,触及:文件触及类型):
        '步骤已关闭则立刻投影，否则暂存到步骤结束'
        智能体=触及.智能体引用()
        if 智能体 is None:
            return
        会话=智能体.session
        if not 自身.步骤已打开(会话):
            自身.排队投影(智能体,触及.路径)
            return
        步骤触及暂存(会话).存入(触及)

    def 会话事件(自身,派发对象:作用域载体,会话:会话,事件:会话事件):
        '只在 step/end 放出打开步骤里暂存的文件触及'
        if 事件.类型!='step/end':
            return
        for 触及 in 步骤触及暂存(会话).取出全部():
            智能体=触及.智能体引用()
            if 智能体 is None:
                continue
            自身.排队投影(智能体,触及.路径)

    def 会话拆除(自身,派发对象:作用域载体,会话:会话):
        '会话拆除时丢掉暂存的步骤触及'
        步骤触及暂存(会话).清空()

    def 预步骤(自身,派发对象:作用域载体,参数:dict,下一环:可调用)->dict:
        '返回进入或拒绝'
        智能体=参数['agent']
        消息列表=参数['messages']
        步骤=参数['step']
        信号=参数['signal'] if 'signal' in 参数 else None
        决定=下一环()
        待处理=收件箱同步工具.待处理列表(智能体)
        期望=自身.组装器.组装(智能体,信号,消息列表,待处理)
        决定消息=决定['messages'] if 'messages' in 决定 and 决定['messages'] is not None else []
        #拒绝或空的第一步只同步收件箱，不把期望插进本步
        if 决定['kind']=='reject' or (步骤==1 and len(决定消息)==0):
            收件箱同步工具.同步(智能体,消息列表,期望)
            return 决定
        for 消息 in 待处理:
            智能体.inbox.移除(消息['id'])
        if 期望 is None or any(指令消息工具.同上下文载荷(消息,期望) for 消息 in 决定消息):
            return 决定
        最后声明=-1
        for 下标,消息 in enumerate(决定消息):
            if 消息 in 消息列表:
                最后声明=下标
        进入=list(决定消息)
        进入.insert(最后声明+1,期望)
        结果=dict(决定)
        结果['messages']=进入
        return 结果

    def 工具结果(自身,派发对象:object,执行:工具执行,结果:dict):
        '根执行按步骤边界投影；嵌套执行上交给父令牌'
        令牌=执行.令牌
        触及列表=自身.执行触及.pop(令牌,[])
        if (not ('isError' in 结果 and 结果['isError'])) and 执行.智能体 is not None:
            自身触及=文件触及.从执行(执行)
            if 自身触及 is not None:
                触及列表.append(自身触及)
        父令牌=执行.父令牌
        if 父令牌 is not None:
            if len(触及列表)>0:
                已有=自身.执行触及.get(父令牌)
                if 已有 is None:
                    自身.执行触及[父令牌]=触及列表
                else:
                    已有.extend(触及列表)
            return
        for 触及 in 触及列表:
            自身.投影触及(触及)


default=智能体命令插件
