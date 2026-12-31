'侧边会话的宿主服务：分叉、按无用归档，以及把已用过的侧边会话记到来源日志上'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import threading
lazy from ...依赖.cordis import 服务
lazy from .归档 import 归档无用的侧边会话,是使用事件
lazy from .分叉 import 分叉侧边会话
lazy from .投影 import 侧边会话投影定义,侧边自身投影定义,记下侧边会话,读取侧边来源
lazy from .策略 import 登记侧边策略
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件

__all__=['侧边聊天服务']

默认标题前缀='侧边对话'
卸载说明='侧边聊天服务正在卸载 (gateway/cancelled)'


class 侧边聊天服务(服务):
    '以 sidechat 登记。界面的分叉与归档都走 fork 与 archiveUnused'
    依赖=[
        'agents','sessions','sessionProjections','sessionQuery','sessionController',
        'agentDefaultModel','workspaceRegistry','systemPrompt',
    ]

    def __init__(自身,上下文:上下文):
        '登记服务名，建按来源分串的锁'
        super().__init__(上下文,'sidechat')
        自身.宿主=上下文
        自身.来源锁={}
        自身.锁表锁=threading.Lock()
        自身.关闭中=False

    def 初始化(自身):
        '登记两条投影与策略段，再听会话事件补记来源'
        上下文=自身.宿主

        def 登记投影():
            '两条投影各交一个拆除器'
            yield 上下文.sessionProjections.登记(侧边会话投影定义)
            yield 上下文.sessionProjections.登记(侧边自身投影定义)
        上下文.副作用(登记投影,'sidechat: projections')

        def 登记策略()->object:
            '策略段的拆除器'
            return 登记侧边策略(上下文)
        上下文.副作用(登记策略,'sidechat: policy section')

        def 会话事件(派发对象:object,会话:会话,事件:会话事件):
            '分叉之后的第一次使用，在来源日志上补一条记录'
            来源=读取侧边来源(上下文.sessionProjections,会话)
            if 来源 is None or 会话.header.get('origin')=='subagent':
                return
            if not 是使用事件(事件):
                return
            自身.记下一条使用(来源,会话.header)

        上下文.监听('session/event',会话事件)

        def 寿命()->可调用:
            '卸下时停止接纳新的分叉与归档'
            def 拆():
                自身.关闭中=True
            return 拆
        上下文.副作用(寿命,'sidechat: close admissions')

    def 来源的锁(自身,标识:str)->object:
        '同一来源的分叉排成一串，编号不会撞'
        with 自身.锁表锁:
            锁=自身.来源锁.get(标识)
            if 锁 is None:
                锁=threading.Lock()
                自身.来源锁[标识]=锁
            return 锁

    def fork(自身,请求:dict)->dict:
        '按来源的请求分一场侧边会话。请求是 dict，交回会话标识'
        if 自身.关闭中:
            raise RuntimeError(卸载说明)
        来源标识=请求['sessionId']
        前缀=请求.get('titlePrefix')
        前缀=默认标题前缀 if 前缀 is None else str(前缀).strip()
        if 前缀=='':
            前缀=默认标题前缀
        with 自身.来源的锁(来源标识):
            if 自身.关闭中:
                raise RuntimeError(卸载说明)
            子标识=分叉侧边会话(自身.宿主,来源标识,前缀)
        return {'sessionId':子标识}

    def archiveUnused(自身,请求:dict)->dict:
        '关掉最后一个页签时问一次：这一场真的没用过就静默归档'
        if 自身.关闭中:
            raise RuntimeError(卸载说明)
        return {'archived':归档无用的侧边会话(自身.宿主,请求['sessionId'])}

    def 记下一条使用(自身,来源标识:str,子头:dict):
        '来源在线就直接记；冷来源先经会话控制器恢复再记'
        上下文=自身.宿主
        来源=上下文.sessions.获取(来源标识)
        if 来源 is not None:
            自身.补记录(来源,子头)
            return
        结果=上下文.sessionController.解析智能体(来源标识)
        if isinstance(结果,dict) and 'error' in 结果:
            上下文.日志.警告(
                '侧边聊天：来源会话“'+str(来源标识)+'”恢复失败，子会话先不记入它的列表：'
                +str(结果['error']))
            return
        恢复=上下文.sessions.获取(来源标识)
        if 恢复 is None:
            上下文.日志.警告('侧边聊天：来源会话“'+str(来源标识)+'”恢复后仍不在线')
            return
        自身.补记录(恢复,子头)

    def 补记录(自身,来源:会话,子头:dict):
        '已经列着的就不重复写'
        上下文=自身.宿主
        已有=上下文.sessionProjections.状态(来源,'sideConversations')
        标识表=[] if 已有 is None else list(已有.标识表)
        if 子头['id'] in 标识表:
            return
        记下侧边会话(来源,子头['id'],子头.get('createdAt',0))
