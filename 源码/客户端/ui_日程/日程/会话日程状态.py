'把共享宿主目录投成某一会话的活动任务'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ..选择器.目录源 import 目录快照

__all__=['会话日程事实']


@数据类(frozen=True)
class 会话日程事实:
    '某一会话还开着的任务。没有活动任务时记录表是空元组'
    记录表:tuple=()

    def 有活动(自身)->bool:
        '至少还有一条活动任务'
        return len(自身.记录表)>0

    def 数量(自身)->int:
        '活动任务条数'
        return len(自身.记录表)


空事实=会话日程事实()


def 用会话日程事实(快照:目录快照,会话标识:str)->会话日程事实:
    '未落定不算有活动任务。刷新中的 loading 仍用上次成功的记录'
    if not 快照.已落定:
        return 空事实
    记录=tuple(
        项 for 项 in 快照.记录表
        if 项.会话标识==会话标识 and 项.状态=='active'
    )
    return 会话日程事实(记录表=记录)
