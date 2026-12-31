'工厂级所有权账本，以及已解析配置与已发表/已准备句柄'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 纤程状态
lazy from ...依赖.工具 import 聚合错误
if 仅类型检查:
    from .驱动器 import 循环智能体

__all__=[
    '不活动状态','工厂所有权','已解析配置','已发表句柄','已准备智能体',
]

不活动状态=frozenset((纤程状态.卸载中,纤程状态.已拆除,纤程状态.失败))#不能拥有或服务新生命周期的纤程状态

class 工厂所有权:
    '工厂级所有权：在线 Agent 拆除，外加配置启动工作'
    def __init__(自身,纤程:object):
        '记下所属纤程'
        自身.纤程=纤程
        自身.接受中=True
        自身.在线智能体=set()#集合里放的是拆除器，不是智能体

    def 是否活动(自身)->bool:
        '工厂是否仍可服务'
        return 自身.接受中 and 自身.纤程.状态 not in 不活动状态

    def 跟踪(自身,拆除:可调用)->可调用:
        '跟踪一个在线 Agent 的共享拆除，直到它跑完'
        自身.在线智能体.add(拆除)
        def 忘掉():
            '从工厂集合忘掉'
            自身.在线智能体.discard(拆除)
        return 忘掉

    def 拆除(自身):
        '拆除工厂。在线 Agent 当场拆完，失败收齐后抛出'
        自身.接受中=False
        失败列表=[]
        for 拆除器 in list(自身.在线智能体):
            try:
                拆除器()
            except BaseException as 错误:
                失败列表.append(错误)#收住，继续拆其余
        if len(失败列表)==1:
            raise 失败列表[0]
        if len(失败列表)>1:
            raise 聚合错误(失败列表,'智能体循环拆除失败')

class 已解析配置:
    '已解析配置：叠好身份的智能体列表，并行上限每次从设置源读取'
    def __init__(自身,条目列表:list,读取上限:可调用):
        '记下叠后条目与上限读取'
        自身.智能体列表=条目列表
        自身._读取上限=读取上限

    @property
    def 最大并行工具调用(自身)->int:
        '穿透读并行上限'
        return 自身._读取上限()

class 已发表句柄:
    '已进入注册表的 Agent 与其记忆化拆除'
    def __init__(自身,智能体:循环智能体,拆除:可调用):
        '记下主体与拆除'
        自身.智能体=智能体
        自身.拆除=拆除

class 已准备智能体:
    '已准备、尚未发表的 Agent 资源'
    def __init__(自身,智能体:循环智能体,发表:可调用,拆除:可调用):
        '记下驱动、发表与拆除'
        自身.智能体=智能体
        自身.发表=发表
        自身.拆除=拆除
