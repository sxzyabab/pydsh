'''客户端日期在进程内算完，描述里只放成品字符串。桥上的 Intl 展开后是空字典，Date 每读一次属性又是一次往返，所以这两处都不调用。
'''
from zoneinfo import ZoneInfo as 区时,ZoneInfoNotFoundError as 时区未找到,available_timezones as 全部区名
from datetime import datetime as 日期时间,timezone as 时区类,timedelta as 时间差
import re
import time

__all__=[
    '规范化客户端时区','毫秒转Z结尾文本',
    '解析瞬间','瞬间文本','本机时区名','时区偏移分钟','时区标签','时区清单',
    '时钟文本','月日文本','年月日时刻文本','年月日时分秒文本','月名',
]

_区名模式=re.compile(r'^[A-Za-z][A-Za-z0-9_+.-]*(?:\/[A-Za-z0-9_+.-]+)+\Z')#严格浏览器区配置：UTC 或 IANA Area/Location
_瞬间形态=re.compile(
    r'^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,3}))?(Z|[+-]\d{2}:\d{2})$'
)#与 Date.toISOString 同形，另收显式偏移

月名=('一月','二月','三月','四月','五月','六月','七月','八月','九月','十月','十一月','十二月')#中文月份名，索引是月号减一

def 规范化客户端时区(时区名):
    '校验调用方上报的 IANA 时区。存进记录的必须是规范名，别名和规范名对不上就不能收'
    if not isinstance(时区名,str) or len(时区名)==0 or 时区名!=时区名.strip() or (时区名!='UTC' and not _区名模式.fullmatch(时区名)):
        return None
    try:
        规范=区时(时区名).key
    except 时区未找到:
        return None
    if 规范!='UTC' and not _区名模式.fullmatch(规范):#ZoneInfo 给出的规范名仍须符合浏览器区形态
        return None
    return 规范

def 区时于(时区):
    '规范化区的时区对象。未知区名或空值回退本机时区'
    if isinstance(时区,str) and 时区!='':
        try:
            return 区时(时区)
        except (时区未找到,ValueError,KeyError,OSError):
            pass
    return 日期时间.now(时区类.utc).astimezone().tzinfo

def 本机时区名():
    '进程所在时区的 IANA 名。系统不给规范名时回退 UTC'
    键=getattr(日期时间.now(时区类.utc).astimezone().tzinfo,'key',None)
    if isinstance(键,str) and 键!='':
        return 键
    return 'UTC'

def 时区清单():
    '可选的 IANA 区名，UTC 在前'
    名单=sorted(全部区名())
    return ['UTC']+[项 for 项 in 名单 if 项!='UTC']

def 解析瞬间(文本):
    'ISO 文本转纪元毫秒。认 Z 与 ±HH:MM 偏移，其余形态返回 None'
    if not isinstance(文本,str):
        return None
    匹配=_瞬间形态.match(文本)
    if 匹配 is None:
        return None
    年,月,日,时,分,秒=(
        int(匹配.group(1)),int(匹配.group(2)),int(匹配.group(3)),
        int(匹配.group(4)),int(匹配.group(5)),int(匹配.group(6)),
    )
    毫秒段=匹配.group(7)
    毫秒=0 if 毫秒段 is None else int(毫秒段.ljust(3,'0'))
    偏移文本=匹配.group(8)
    if 偏移文本=='Z':
        偏移=时区类.utc
    else:
        符号=-1 if 偏移文本[0]=='-' else 1
        偏移=时区类(符号*时间差(hours=int(偏移文本[1:3]),minutes=int(偏移文本[4:6])))
    try:
        时刻=日期时间(年,月,日,时,分,秒,毫秒*1000,tzinfo=偏移)
    except ValueError:#月日越界时 datetime 拒绝构造
        return None
    return int(时刻.timestamp()*1000)

def 瞬间文本(毫秒):
    '纪元毫秒转 YYYY-MM-DDTHH:MM:SS.mmmZ。与 Date.toISOString 对齐'
    时刻=日期时间.fromtimestamp(毫秒/1000,时区类.utc)
    return 时刻.strftime('%Y-%m-%dT%H:%M:%S.')+f'{时刻.microsecond//1000:03d}Z'

def 毫秒转Z结尾文本(毫秒):
    '纪元毫秒转成 YYYY-MM-DDTHH:MM:SS.mmmZ 的 UTC 文本。与 JavaScript Date.toISOString 对齐'
    时刻=日期时间.fromtimestamp(毫秒/1000,时区类.utc)
    return 时刻.strftime('%Y-%m-%dT%H:%M:%S.')+f'{时刻.microsecond//1000:03d}Z'

def 本地时刻(毫秒,时区=None):
    '纪元毫秒换算到目标时区的时刻'
    return 日期时间.fromtimestamp(毫秒/1000,时区类.utc).astimezone(区时于(时区))

def 时区偏移分钟(时区,毫秒=None):
    '该瞬间在目标时区的 UTC 偏移分钟。算不出返回 None'
    if 毫秒 is None:
        毫秒=int(time.time()*1000)
    try:
        偏移=本地时刻(毫秒,时区).utcoffset()
    except (OverflowError,OSError,ValueError):
        return None
    if 偏移 is None:
        return None
    return int(偏移.total_seconds()//60)

def 时区标签(时区,毫秒=None):
    'UTC 偏移加区名。UTC 本身只写偏移，其余附区名'
    if not isinstance(时区,str) or 时区=='':
        时区=本机时区名()
    分钟=时区偏移分钟(时区,毫秒)
    if 分钟 is None:
        return 时区
    绝对=abs(分钟)
    偏移='UTC'+('-' if 分钟<0 else '+')+str(绝对//60).zfill(2)+':'+str(绝对%60).zfill(2)
    if 时区=='UTC':
        return 偏移
    return 偏移+' · '+时区

def 时钟文本(小时,分钟,秒=None):
    '两位时钟。秒为 0 或未给时省略秒'
    文=str(小时).zfill(2)+':'+str(分钟).zfill(2)
    if 秒 is not None and 秒!=0:
        文=文+':'+str(秒).zfill(2)
    return 文

def 月日文本(毫秒,时区=None):
    '同一年内显示月日与时分'
    时刻=本地时刻(毫秒,时区)
    return str(时刻.month)+'月'+str(时刻.day)+'日 '+时钟文本(时刻.hour,时刻.minute)

def 年月日时刻文本(毫秒,时区=None):
    '带年份的月日与时分'
    时刻=本地时刻(毫秒,时区)
    return str(时刻.year)+'年'+str(时刻.month)+'月'+str(时刻.day)+'日 '+时钟文本(时刻.hour,时刻.minute)

def 年月日时分秒文本(毫秒,时区=None):
    '带年份、时分与秒。工具详情与时间字段用'
    时刻=本地时刻(毫秒,时区)
    return (
        str(时刻.year)+'年'+str(时刻.month)+'月'+str(时刻.day)+'日 '
        +时钟文本(时刻.hour,时刻.minute,时刻.second)
    )
