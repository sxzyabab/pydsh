'统计表上的时间、词数、百分比'
from __future__ import annotations
lazy import datetime
lazy import math
lazy from .用量 import 是数

__all__=[
    '破折号','格式毫秒','格式词数','格式短词数','格式词数增量','格式字符',
    '格式速度','格式百分','格式时钟','格式短日期','格式日期毫秒','格式步时钟','格式日期','条份额',
]

破折号='—'
减号='−'


def 舍入(数值:int|float)->int:
    '对齐 Math.round：半数朝正无穷'
    return math.floor(数值+0.5)


def 定点(数值:int|float,位数:int)->str:
    '固定小数位。半数朝正无穷'
    因子=10**位数
    整=math.floor(数值*因子+0.5)/因子
    return format(整,'.'+str(位数)+'f')


def 补(数:int,宽度:int=2)->str:
    '左侧补零'
    return str(数).zfill(宽度)


def 本地(毫秒:int|float)->object:
    '本机墙上时钟'
    return datetime.datetime.fromtimestamp(毫秒/1000)


def 格式毫秒(数值:object)->str:
    '超过一分钟用分钟，超过一秒用秒，否则毫秒'
    if not 是数(数值):
        return 破折号
    if 数值>=60000:
        return 定点(数值/60000,1)+' min'
    if 数值>=1000:
        return 定点(数值/1000,2)+' s'
    return str(舍入(数值))+' ms'


def 格式词数(数值:object)->str:
    '千分位，给提示用'
    if not 是数(数值):
        return 破折号
    文=str(舍入(数值))
    负=''
    if 文.startswith('-'):
        负='-'
        文=文[1:]
    出=''
    while len(文)>3:
        出=','+文[-3:]+出
        文=文[:-3]
    return 负+文+出


def 格式短词数(数值:object)->str:
    '到一千万改用 M，否则用 K'
    if not 是数(数值):
        return 破折号
    if 数值>=10000000:
        return 定点(数值/1000000,1)+'M'
    if 数值>=1000:
        return 定点(数值/1000,1)+'K'
    return 定点(数值/1000,2)+'K'


def 格式词数增量(数值:object)->str:
    '带符号的短词数。没有增量就是空串'
    if not 是数(数值):
        return ''
    号='+' if 数值>=0 else 减号
    return 号+格式短词数(abs(数值))


def 格式字符(数值:object)->str:
    '超过一千收成 K。零和没记都是破折号'
    if not 是数(数值) or 数值<=0:
        return 破折号
    if 数值>=1000:
        return 定点(数值/1000,1)+'K'
    return str(舍入(数值))


def 格式速度(数值:object)->str:
    '每秒词数，一位小数'
    if not 是数(数值):
        return 破折号
    return 定点(数值,1)+' tok/s'


def 格式百分(数值:object)->str:
    '0 到 1 的比例写成两位百分数'
    if not 是数(数值):
        return 破折号
    return 定点(数值*100,2)+'%'


def 格式时钟(数值:object)->str:
    '当天的时分秒'
    if not 是数(数值):
        return 破折号
    时刻=本地(数值)
    return 补(时刻.hour)+':'+补(时刻.minute)+':'+补(时刻.second)


def 盖戳(数值:object,全日期:bool,带毫秒:bool)->str:
    '日期或月日，加秒，可选毫秒'
    if not 是数(数值):
        return 破折号
    时刻=本地(数值)
    if 全日期:
        日=str(时刻.year)+'-'+补(时刻.month)+'-'+补(时刻.day)
    else:
        日=补(时刻.month)+'-'+补(时刻.day)
    钟=补(时刻.hour)+':'+补(时刻.minute)+':'+补(时刻.second)
    if 带毫秒:
        return 日+' '+钟+'.'+补(时刻.microsecond//1000,3)
    return 日+' '+钟


def 格式短日期(数值:object)->str:
    '月日和时分。完整日期放在提示里'
    if not 是数(数值):
        return 破折号
    时刻=本地(数值)
    return 补(时刻.month)+'-'+补(时刻.day)+' '+补(时刻.hour)+':'+补(时刻.minute)


def 格式日期毫秒(数值:object)->str:
    '完整时间戳，含毫秒'
    return 盖戳(数值,True,True)


def 格式步时钟(数值:object)->str:
    '步骤开始：月日、时分秒、毫秒'
    return 盖戳(数值,False,True)


def 格式日期(数值:object)->str:
    '完整日期和时分秒'
    return 盖戳(数值,True,False)


def 条份额(总计:int|float,刻度:object)->float:
    '平方根刻度。同组最长的一条占满'
    if not 是数(刻度) or 刻度<=0:
        return 1
    if 总计<=0:
        return 0
    return min(1,math.sqrt(总计/刻度))
