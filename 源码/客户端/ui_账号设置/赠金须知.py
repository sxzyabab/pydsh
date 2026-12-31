'一次登录里的赠金通知：同时只显示一张，一次只确认一笔'
from __future__ import annotations
lazy from datetime import datetime,timezone

__all__=['赠金到期工具']


class 赠金到期工具:
    '赠金到期时刻的解析与过期判定'

    @staticmethod
    def 解析到期毫秒(文本:object)->int|None:
        '解析 ISO 到期时刻。解析不了返回 None'
        if not isinstance(文本,str) or 文本=='':
            return None
        try:
            时刻=datetime.fromisoformat(文本.replace('Z','+00:00'))
        except ValueError:
            return None
        if 时刻.tzinfo is None:
            时刻=时刻.replace(tzinfo=timezone.utc)
        return int(时刻.timestamp()*1000)

    @staticmethod
    def 已过期(到期于:object,时刻:int)->bool:
        '解析不了的时间不算过期，通知仍然显示'
        到期=赠金到期工具.解析到期毫秒(到期于)
        if 到期 is None:
            return False
        return 到期<=时刻
