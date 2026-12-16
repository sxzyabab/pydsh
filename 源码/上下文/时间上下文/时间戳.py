'生产与回放校验共用的、形如 ISO 的时钟上下文时间戳格式化。格式化器持有规范时区名'
import os
from datetime import datetime as 日期时间,timezone as 时区类,timedelta as 时间差
from zoneinfo import ZoneInfo as 区时
from .异常 import 时间戳错误

def 创建时间戳格式化器(时区=None):
    '创建持久时钟读数所用的精确格式化器。显式展示时区，或 None 表示进程回退时区'
    if 时区 is None:
        时区名=None
        if 'TZ' in os.environ:
            环境时区=os.environ['TZ']
            if isinstance(环境时区,str) and len(环境时区)>0:
                时区名=区时(环境时区).key
        if 时区名 is None:
            本地=日期时间.now(时区类.utc).astimezone()#从带时区的 UTC 取系统时区
            信息=本地.tzinfo
        if hasattr(信息,'key'):
            时区名=信息.key
            if not (isinstance(时区名,str) and len(时区名)>0):
                时区名=None
        if 时区名 is None:
            raise 时间戳错误('time-context：无法解析系统时区')
    else:
        时区名=区时(时区).key
    return 时间戳格式化器(时区名)

def 格式化时间戳(此刻,格式化器,时区):
    '把纪元毫秒格式化为带偏移与 IANA 时区的、形如 ISO 的时间戳'
    时刻=(日期时间(1970,1,1,tzinfo=时区类.utc)+时间差(milliseconds=此刻)).astimezone(格式化器.时区对象)#整数纪元毫秒换到目标时区
    年文本=str(时刻.year).zfill(4)
    月文本=str(时刻.month).zfill(2)
    日文本=str(时刻.day).zfill(2)
    时文本=str(时刻.hour).zfill(2)
    分文本=str(时刻.minute).zfill(2)
    秒文本=str(时刻.second).zfill(2)
    偏移量=时刻.utcoffset()
    if 偏移量 is None:
        偏移秒=0
    else:
        偏移秒=int(偏移量.total_seconds())
    if 偏移秒>=0:
        符号='+'
    else:
        符号='-'
    绝对值=abs(偏移秒)
    偏移时=绝对值//3600
    偏移分=(绝对值%3600)//60
    偏移=符号+str(偏移时).zfill(2)+':'+str(偏移分).zfill(2)
    return 年文本+'-'+月文本+'-'+日文本+'T'+时文本+':'+分文本+':'+秒文本+偏移+'['+时区+']'

class 时间戳格式化器:
    '带稳定数字本地字段与长数字偏移的格式化器'
    def __init__(自身,时区名):
        '按规范 IANA 时区名构造'
        自身.时区名=时区名
        自身.时区对象=区时(时区名)
