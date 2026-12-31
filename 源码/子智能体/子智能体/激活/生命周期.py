'生命周期边：subagent/start 与 subagent/end 的发出与停止原因折叠'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import uuid
lazy from ....依赖.工具 import 获取内部数据#读事件总线内部成员
lazy from ....内核.智能体 import 已消费工作工具
lazy from ..类型.类型 import 子智能体运行信息,子智能体运行结束信息,子智能体结果
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=[
    '生命周期发出器','生命周期工具','激活观察者',
]

class 生命周期工具:
    '生命周期边的载荷整理与停止原因折叠'
    @staticmethod
    def 渲染抛值(抛出值:object)->str:
        '渲染任何监听器抛出的值，不让强制转换逃出隔离'
        try:
            if isinstance(抛出值,BaseException):
                return 抛出值.__class__.__name__+': '+str(抛出值)
            return str(抛出值)
        except TypeError:
            return '<不可渲染的抛出值>'

    @staticmethod
    def 纪元停止原因(事件列表:list)->str:
        '本子体纪元为何结束，供终态生命周期边与管理器自己的父投递使用。子体自己的日志是权威'
        折叠=已消费工作工具.折叠已消费工作(事件列表)
        结束=折叠['end'] if isinstance(折叠,dict) and 'end' in 折叠 else None
        丢弃未跑=折叠['droppedUnrun'] if isinstance(折叠,dict) and 'droppedUnrun' in 折叠 else None
        种类=None
        if isinstance(结束,dict) and 'data' in 结束 and isinstance(结束['data'],dict):
            原因=结束['data']['reason'] if 'reason' in 结束['data'] else None
            种类=原因['kind'] if isinstance(原因,dict) and 'kind' in 原因 else None
        if 种类=='max-tokens':
            return 'max-tokens'
        if 种类=='aborted' or 种类=='interrupted':
            return 'aborted'
        if 种类=='error':
            return 'error'
        if 种类=='blocked':
            return 'refusal'
        if 种类 is None or 种类=='completed':
            return 'aborted' if 丢弃未跑 else 'completed'
        return 'error'

class 生命周期发出器:
    '本缝每条边都经其发布的带隔离发射器。每个监听器独立隔离：同步抛出会被记录，而不饿死对等监听器'
    def __init__(自身,上下文:上下文,载体:可调用):
        '记下上下文与作用域载体解析'
        自身._上下文=上下文
        自身._载体=载体

    def 发出(自身,名称:str,信息:object,父智能体:object=None):
        '发布一条生命周期边'
        if 父智能体 is None:
            派发参数=[名称,信息]
        else:
            派发参数=[自身._载体(父智能体),名称,信息]
        事件总线=获取内部数据(自身._上下文,'属性链')['事件']#不经壳
        for 回调 in 获取内部数据(事件总线,'解析监听器')(事件总线,'emit',派发参数):
            try:
                回调(信息)
            except BaseException as 错误:
                自身._上下文.日志.警告('subagent: '+名称+' listener threw: '+生命周期工具.渲染抛值(错误))

class 激活观察者:
    '一次驻留纪元的开始边和结算边。事件载荷是跨包身份字典，保持原键'
    def __init__(自身,发出器:生命周期发出器,身份:子智能体运行信息,父智能体:object):
        '记下发射器、身份载荷与委托父'
        自身._发出器=发出器
        自身._身份=身份
        自身._父智能体=父智能体

    @classmethod
    def 新建(类,发出器:生命周期发出器,提供方:str,子标识:str,父智能体:object)->激活观察者:
        '为一次本地或外部激活的驻留纪元建造观察者。驻留前的创建失败不发生命周期边'
        身份=子智能体运行信息(str(uuid.uuid4()),提供方,子标识,False)#开始时还不知道是不是本地
        return 类(发出器,身份,父智能体)

    def 开始(自身,子:object=None):
        '纪元驻留后发布开始边。本地子是智能体，外部执行为空'
        自身._身份=子智能体运行信息(
            自身._身份.运行标识,自身._身份.提供方,自身._身份.标识,子 is not None,
        )
        自身._发出器.发出('subagent/start',自身._身份,自身._父智能体)

    def 结算(自身,结果:子智能体结果):
        '拆除结局已知后恰好发布一次终态边'
        输出=结果.输出 if 结果.输出 is not None else ()
        最后=输出 if len(输出)>0 else None
        载荷=子智能体运行结束信息(
            自身._身份.运行标识,自身._身份.提供方,自身._身份.标识,自身._身份.本地,
            结果.停止原因,最后,
        )
        自身._发出器.发出('subagent/end',载荷,自身._父智能体)
