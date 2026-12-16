import time as 时间模块#墙钟
from datetime import datetime as 日期时间,timedelta as 时间增量#本地午夜

__all__=['用日历日','日历日席位']#仅中文公开名

def 本地日起点(毫秒):
    '某瞬间对应的本地午夜毫秒'
    时刻=日期时间.fromtimestamp(毫秒/1000)
    午夜=时刻.replace(hour=0,minute=0,second=0,microsecond=0)
    return int(午夜.timestamp()*1000)


def 距下一本地午夜毫秒(毫秒):
    '至少 1ms，避免 0 定时器'
    时刻=日期时间.fromtimestamp(毫秒/1000)
    次日=(时刻+时间增量(days=1)).replace(
        hour=0,minute=0,second=0,microsecond=0)
    return max(int(次日.timestamp()*1000)-毫秒,1)


def 用日历日(现在=None):
    '当前本地日的午夜毫秒'
    if 现在 is None:
        现在=int(时间模块.time()*1000)
    return 本地日起点(现在)

class 日历日席位:
    '挂载后武装午夜定时器的逻辑结构'

    def __init__(自身):
        '初始为当日午夜'
        自身.日=用日历日()
        自身._定时=None#句柄占位

    def 武装(自身,现在=None):
        '推进日席位并返回距下一午夜毫秒'
        if 现在 is None:
            现在=int(时间模块.time()*1000)
        自身.日=本地日起点(现在)
        return 距下一本地午夜毫秒(现在)

    def 当前(自身):
        '当前本地日午夜毫秒'
        return 自身.日
