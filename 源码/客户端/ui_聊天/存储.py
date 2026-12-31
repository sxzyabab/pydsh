from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from .应用 import 聊天状态

__all__=['展开记录查询']


class 展开记录查询:
    '手动展开记录上的一次判断'
    @staticmethod
    def 回合过程是否打开(状态:聊天状态,规格:dict,默认打开:bool)->bool:
        '读者对当前回答代的选择优先。否则最新完成回合保持打开，更早的回合收起'
        回合=规格['turn']
        已存=None
        for 条目 in 状态.展开记录:
            if 条目.回合==回合:
                已存=条目
                break
        回答步=规格['answerStep'] if 规格.get('answerStep') is not None else 0
        if 已存 is None or 已存.回答步!=回答步:
            return 默认打开
        return not 已存.收起
