'已归档会话准入闸门：已归档会话及其子智能体后代在还原前不得跑模型步骤'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['已归档会话闸门插件']

class 已归档会话闸门插件:
    '在 agent/pre-step 上拒绝已归档谱系的步骤'
    依赖=['agents','sessions','workspaceRegistry']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    @staticmethod
    def 已归档会话之下(上下文:上下文,智能体:object)->bool:
        '智能体所属会话或其子智能体谱系上的祖先是否已归档。分叉会话是独立对话'
        归档=上下文.workspaceRegistry.归档会话标识列
        头=智能体.session.header
        走过的会话=set()
        while 头['id'] not in 走过的会话:
            if 头['id'] in 归档:
                return True
            走过的会话.add(头['id'])
            if ('origin' not in 头 or 头['origin']!='subagent'
                or 'parentSession' not in 头 or 头['parentSession'] is None):
                return False
            父=上下文.sessions.获取(头['parentSession'])
            if 父 is None:
                return 头['parentSession'] in 归档
            头=父.header
        return False

    def 初始化(自身):
        '监听 agent/pre-step 并拒绝已归档谱系'
        上下文=自身.上下文
        def 预步骤(派发对象:object,载荷:dict,下一步:可调用)->dict:
            '已归档则拒绝，否则交给下游'
            if 已归档会话闸门插件.已归档会话之下(上下文,载荷['agent']):
                return {'kind':'reject'}
            return 下一步()
        上下文.监听('agent/pre-step',预步骤)

default=已归档会话闸门插件
