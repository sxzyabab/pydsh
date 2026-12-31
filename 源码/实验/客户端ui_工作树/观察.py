'''被跟随会话的工作树观察。

一个会话的所有跟随方共用一个观察对象，最后一个跟随方离开时结束。'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy import os
lazy from .类型 import 工作树界面状态

__all__=['会话观察','观察表']


@数据类
class 会话观察:
    '一个被跟随会话的最近状态与跟随方计数'
    会话标识:str
    跟随方:int=0
    状态:工作树界面状态|None=None


class 观察表:
    '按会话标识索引的观察对象表'

    def __init__(自身):
        '空表'
        自身._表={}

    def 状态(自身,上下文:object,会话:object)->工作树界面状态:
        '读该会话的工作树状态。第一次读取时建观察对象'
        标识=会话.id
        观察=自身._表.get(标识)
        if 观察 is None:
            观察=会话观察(标识)
            自身._表[标识]=观察
        if 观察.状态 is None:
            观察.状态=自身._检查(上下文,会话)
        return 观察.状态

    def 重新检查(自身,上下文:object,会话:object)->工作树界面状态:
        '重新检查被跟随会话的检出'
        标识=会话.id
        观察=自身._表.get(标识)
        if 观察 is None:
            观察=会话观察(标识)
            自身._表[标识]=观察
        观察.状态=自身._检查(上下文,会话)
        return 观察.状态

    def 忘记(自身,会话标识:str):
        '跟随方全部离开时丢掉观察'
        自身._表.pop(会话标识,None)

    @staticmethod
    def _检查(上下文:object,会话:object)->工作树界面状态:
        '''检查检出能否承载工作树。

        目录不是 Git 检出时给出 not-git；会话目录就是源检出时给 no-worktree。'''
        会话头=会话.header
        目录=会话头['cwd'] if 'cwd' in 会话头 else None
        if 目录 is None:
            return 工作树界面状态(None,None,'not-git')
        服务=上下文.获取服务('worktrees',False)
        if 服务 is None:
            return 工作树界面状态(目录,None,'not-git')
        状态=服务.会话状态(会话)
        return 工作树界面状态(
            目录,
            状态.get('checkout') if isinstance(状态,dict) else None,
            状态.get('unavailable') if isinstance(状态,dict) else None,
            状态.get('branch') if isinstance(状态,dict) else None,
            状态.get('base') if isinstance(状态,dict) else None,
            bool(状态.get('waiting')) if isinstance(状态,dict) else False,
            bool(状态.get('creating')) if isinstance(状态,dict) else False,
            bool(状态.get('missing')) if isinstance(状态,dict) else False,
            状态.get('failure') if isinstance(状态,dict) else None,
        )
