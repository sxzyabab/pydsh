from __future__ import annotations
lazy import time as 时间模块#墙钟
lazy from datetime import datetime as 日期时间,timedelta as 时间增量#本地午夜

__all__=['本地日','日历日席位']#仅中文公开名


class 本地日:
    '本地午夜毫秒的换算'
    @staticmethod
    def 本地日起点(毫秒:int|float)->int:
        '某瞬间对应的本地午夜毫秒'
        时刻=日期时间.fromtimestamp(毫秒/1000)
        午夜=时刻.replace(hour=0,minute=0,second=0,microsecond=0)
        return int(午夜.timestamp()*1000)

    @staticmethod
    def 距下一本地午夜毫秒(毫秒:int|float)->int:
        '至少 1ms，避免 0 定时器'
        时刻=日期时间.fromtimestamp(毫秒/1000)
        次日=(时刻+时间增量(days=1)).replace(
            hour=0,minute=0,second=0,microsecond=0)
        return max(int(次日.timestamp()*1000)-毫秒,1)

    @staticmethod
    def 用日历日(现在:int|float|None=None)->int:
        '当前本地日的午夜毫秒'
        if 现在 is None:
            现在=int(时间模块.time()*1000)
        return 本地日.本地日起点(现在)


class 日历日席位:
    '挂载后武装午夜定时器的逻辑结构'
    def __init__(自身):
        '初始为当日午夜'
        自身.日=本地日.用日历日()
        自身._定时=None#句柄占位

    def 武装(自身,现在:int|float|None=None)->int:
        '推进日席位并返回距下一午夜毫秒'
        if 现在 is None:
            现在=int(时间模块.time()*1000)
        自身.日=本地日.本地日起点(现在)
        return 本地日.距下一本地午夜毫秒(现在)

    def 当前(自身)->int:
        '当前本地日午夜毫秒'
        return 自身.日
