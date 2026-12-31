'用户的暂停和继续。经过的等待只允许再请求一次，不能当成成功或失败'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import replace as 替换
lazy from ..记录.校验批注 import 报告目标,时间线控制结局
if 仅类型检查:
    from ..记录.校验批注 import 时间线批注,树目标,任务目标

__all__=['控制等待毫秒','控制工具']

控制等待毫秒=2*60000


class 控制工具:
    '暂停与继续请求的范围重叠判断、待定查找与结局调和'
    @staticmethod
    def 控制目标重叠(左:树目标 |任务目标 |报告目标,右:树目标 |任务目标 |报告目标,树表:list)->bool:
        '两条请求是否碰到同一支工作'
        if isinstance(左,报告目标) or isinstance(右,报告目标) or 左.树!=右.树:
            return False
        if 左.种类=='tree' or 右.种类=='tree':
            return True
        树=None
        for 项 in 树表:
            if 项['id']==左.树:
                树=项
                break

        def 包含(父标识:str,子标识:str)->bool:
            '子任务是否落在这个父级下面，含它自己'
            见过=set()
            标识=子标识
            while 标识 is not None and 标识 not in 见过:
                if 标识==父标识:
                    return True
                见过.add(标识)
                标识=控制工具.父级(树,标识)
            return False

        return 包含(左.任务,右.任务) or 包含(右.任务,左.任务)

    @staticmethod
    def 待定控制(批注表:list,目标:树目标 |任务目标,树表:list,现在:int)->时间线批注|None:
        '还在确认窗口里的最新请求'
        for 项 in reversed(批注表):
            控制=项.控制
            if 控制 is None or 控制.结局 is not None:
                continue
            if 现在-项.创建时刻>=控制等待毫秒:
                continue
            if 控制工具.控制目标重叠(项.目标,目标,树表):
                return 项
        return None

    @staticmethod
    def 调和控制(批注:时间线批注,树表:list,时刻:object)->时间线批注:
        '回执只确认计划里记下的状态，不证明外面的副作用已经停了'
        控制=批注.控制
        目标=批注.目标
        if 控制 is None or isinstance(目标,报告目标):
            return 批注
        结局=控制.结局
        if 结局 is not None and 结局.状态!='answered':
            return 批注
        树=None
        for 项 in 树表:
            if 项['id']==目标.树:
                树=项
                break
        叶子=None if 树 is None else 控制工具.范围内叶子(树,目标)
        未完成=[] if 叶子 is None else [任务 for 任务 in 叶子 if 任务.状态!='done']
        if 叶子 is None or len(叶子)==0:
            状态='unavailable'
        elif len(未完成)==0:
            状态='completed'
        elif 控制.动作=='pause':
            if all(任务.状态=='paused' or 任务.状态=='blocked' for 任务 in 未完成):
                状态='applied'
            else:
                状态=None
        elif any(任务.状态=='active' for 任务 in 未完成):
            状态='applied'
        else:
            状态=None
        if 状态 is None:
            return 批注
        下一控制=替换(控制,结局=时间线控制结局(状态,max(批注.创建时刻,时刻)))
        return 替换(批注,控制=下一控制)

    @staticmethod
    def 父级(树:dict|None,标识:str)->object:
        '找不到任务就断掉这条链'
        if 树 is None:
            return None
        for 任务 in 树['tasks']:
            if 任务.标识==标识:
                return 任务.父级
        return None

    @staticmethod
    def 范围内叶子(树:dict,目标:树目标 |任务目标)->list|None:
        '按叶子算，不把组上的暂停标签当成整支已经停下'
        if 目标.种类=='task':
            还在=False
            for 任务 in 树['tasks']:
                if 任务.标识==目标.任务 and 任务.状态!='retired':
                    还在=True
                    break
            if not 还在:
                return None
        标识集=set()
        if 目标.种类=='task':
            标识集.add(目标.任务)
        大小=-1
        while 大小!=len(标识集):
            大小=len(标识集)
            for 任务 in 树['tasks']:
                if 任务.父级 is not None and 任务.父级 in 标识集:
                    标识集.add(任务.标识)
        父级=set()
        for 任务 in 树['tasks']:
            if 任务.状态!='retired':
                父级.add(任务.父级)
        叶子=[]
        for 任务 in 树['tasks']:
            if 任务.状态=='retired' or 任务.标识 in 父级:
                continue
            if 目标.种类=='tree' or 任务.标识 in 标识集:
                叶子.append(任务)
        return 叶子
