'生产与回放校验共用的、形如 ISO 的时钟上下文时间戳格式化。格式化器只持规范时区名'
from __future__ import annotations
lazy import os
lazy from dataclasses import dataclass as 数据类
lazy from datetime import datetime as 日期时间,timezone as 时区类,timedelta as 时间差
lazy from zoneinfo import ZoneInfo as 区时
lazy from .异常 import 时间戳错误


@数据类(frozen=True)
class 时间戳格式化器:
    '带稳定数字本地字段与长数字偏移的格式化器'
    时区名:str

    @classmethod
    def 从时区名(类,时区:str|None=None)->时间戳格式化器:
        '创建持久时钟读数所用的精确格式化器。显式展示时区，或 None 表示进程回退时区'
        if 时区 is None:
            return 类.从进程时区()
        return 类(区时(时区).key)

    @classmethod
    def 从进程时区(类)->时间戳格式化器:
        '按 TZ 环境变量或系统时区构造；两者都拿不到规范名时抛'
        环境时区=os.environ['TZ'] if 'TZ' in os.environ else ''
        if len(环境时区)>0:
            return 类(区时(环境时区).key)
        本地=日期时间.now(时区类.utc).astimezone()#从带时区的 UTC 取系统时区
        键=getattr(本地.tzinfo,'key',None)
        if not isinstance(键,str) or len(键)==0:
            raise 时间戳错误('time-context：无法解析系统时区')
        return 类(键)

    def 格式化(自身,此刻:int)->str:
        '把纪元毫秒格式化为带偏移与 IANA 时区的、形如 ISO 的时间戳。时区标签取自自身'
        时刻=(日期时间(1970,1,1,tzinfo=时区类.utc)+时间差(milliseconds=此刻)).astimezone(区时(自身.时区名))#整数纪元毫秒换到目标时区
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
        return 年文本+'-'+月文本+'-'+日文本+'T'+时文本+':'+分文本+':'+秒文本+偏移+'['+自身.时区名+']'

