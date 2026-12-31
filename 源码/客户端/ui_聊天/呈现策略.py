from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .聊天设置 import 折叠时机表
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .转录视图 import 转录视图策略

__all__=['折叠时机表','呈现档','呈现策略源']


@数据类(frozen=True)
class 呈现档:
    '一档工作步骤呈现。档位与收起时机共同决定这一页怎么折叠'
    模式:str
    折完成回合:bool
    步骤分组:str
    实时过程细节:bool
    结算推理预览:bool
    收起时机:str


class 呈现策略表:
    '四档呈现与两份收起时机的组合。同一对选择始终是同一份对象'
    底=(
        ('compact',True,'collapsed',False,False),
        ('standard',True,'collapsed',True,True),
        ('detailed',True,'history',True,True),
        ('verbose',False,'none',False,True),
    )

    @staticmethod
    def 带时机(折叠时机:str)->dict:
        '四档都带上同一份收起时机'
        结果={}
        for 模式,折完成,分组,实时,预览 in 呈现策略表.底:
            结果[模式]=呈现档(
                模式=模式,
                折完成回合=折完成,
                步骤分组=分组,
                实时过程细节=实时,
                结算推理预览=预览,
                收起时机=折叠时机,
            )
        return 结果


时机策略={
    'completion':呈现策略表.带时机('completion'),
    'next-input':呈现策略表.带时机('next-input'),
}


class 呈现策略源:
    '呈现策略的读订面。不自己订阅，快照跟着转录策略的两份偏好走'
    def __init__(自身,上下文:上下文,转录:转录视图策略):
        '记下转录策略与广播来源'
        自身.上下文=上下文
        自身.转录=转录
        自身.上次=时机策略[转录.读折叠时机()][转录.读模式()]

    def 读快照(自身)->呈现档:
        '按当前模式和收起时机取稳定策略。同一对选择始终是同一份对象'
        return 时机策略[自身.转录.读折叠时机()][自身.转录.读模式()]

    def 订(自身,监听:可调用)->可调用:
        '转录档或收起时机变了就通知，两份偏好都没变就不叫'
        def 变化(*_忽略:object):
            '广播不带载荷，先比对这一份策略'
            下一=自身.读快照()
            if 下一 is 自身.上次:
                return
            自身.上次=下一
            监听()
        return 自身.上下文.监听('chat/transcript-changed',变化)

    @staticmethod
    def 导出(上下文:上下文,转录:转录视图策略)->呈现策略源:
        '不自己订阅。快照跟着转录策略的两份偏好走'
        return 呈现策略源(上下文,转录)
