'会话定义注册表共用的生命周期和稳定条目'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....基础设施.通用工具 import 设置内部数据
lazy from ..异常 import 对话错误
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['会话定义注册表']


class 会话定义注册表:
    '按登记顺序给出稳定的定义列表'
    def __init__(自身,上下文:上下文):
        '定义挂在调用方上下文的 effect 上'
        自身.ctx=上下文
        自身.定义表={}
        自身.缓存=[]
        设置内部数据(自身,'追踪器',{'属性':'ctx'})

    def entries(自身)->list:
        '当前定义，引用稳定到下一次刷新'
        return 自身.缓存

    def 登记定义(自身,定义键:object,定义:object,重复消息:str,效果名:str)->可调用:
        '同一个键不能登记两次。返回可重复调用的拆除'
        if 定义键 in 自身.定义表:
            raise 对话错误(重复消息)
        所有者=自身.ctx
        def 挂上():
            '放进表并在拆除时摘掉'
            自身.定义表[定义键]=定义
            自身.刷新()
            def 拆():
                '只有还是这一份才摘'
                if 自身.定义表.get(定义键) is not 定义:
                    return
                del 自身.定义表[定义键]
                自身.刷新()
            return 拆
        拆除=所有者.effect(挂上,效果名)
        def 再拆():
            '幂等拆除'
            if callable(拆除):
                拆除()
        return 再拆

    def 刷新(自身):
        '缓存当前值并广播'
        自身.缓存=list(自身.定义表.values())
        自身.ctx.广播('conversation/definitions-changed')
