from datetime import datetime as 日期时间类,timezone as 时区类#带时区的日期时间
from time import time_ns as 读纪元纳秒#纪元纳秒，整数折毫秒不经过浮点
__all__=['当前毫秒','毫秒转UTC的ISO文本','当前UTC的ISO文本','毫秒转UTC的ISO文本带Z']#仅中文公开名

UTC时区=时区类.utc#UTC

def 当前毫秒()->int:
    '当前时刻的 Unix 纪元毫秒，整数'
    return 读纪元纳秒()//1000000#向下取整到毫秒

def 毫秒转UTC的ISO文本(毫秒:int|float)->str:
    '纪元毫秒转为带+00:00偏移的UTC的ISO8601文本'
    return 日期时间类.fromtimestamp(毫秒/1000,UTC时区).isoformat()#带 +00:00

def 当前UTC的ISO文本()->str:
    '当前时刻的带+00:00偏移的UTC的ISO8601文本'
    return 日期时间类.now(UTC时区).isoformat()#带时区的当前 UTC

def 毫秒转UTC的ISO文本带Z(毫秒:int|float)->str:
    '纪元毫秒转为以 Z 结尾的UTC的ISO8601文本，毫秒固定三位小数'
    return 日期时间类.fromtimestamp(毫秒/1000,UTC时区).isoformat(timespec='milliseconds').replace('+00:00','Z')#与 JS Date 的写法一致
