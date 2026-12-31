'''四位年瞬间、偏移瞬间、本地日历与 IANA 时区，以及本地时刻的展示文本。

datetime 只能表示 1 到 9999 年，负偏移在元年附近会落到 0 年，
所以公历与纪元的换算走整数日序，不走 fromtimestamp。
'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from datetime import datetime as 日期时间,timedelta as 时间差,timezone as 时区类
lazy from zoneinfo import (
    TZPATH as 时区路径,
    ZoneInfo as 区时,
    ZoneInfoNotFoundError as 时区未找到,
    available_timezones as 全部区名,
)
lazy import os
lazy import re
lazy import time

lazy from .异常 import 瞬间格式错误,日历格式错误,时区非法错误


四位年下界毫秒=-62135596800000#0001-01-01T00:00:00.000Z
四位年上界毫秒=253402300799999#9999-12-31T23:59:59.999Z
日毫秒=86400000
协调时别名=('Etc/UTC','Etc/Zulu','Etc/Universal','Etc/Greenwich')
月名=('一月','二月','三月','四月','五月','六月','七月','八月','九月','十月','十一月','十二月')#中文月份名，索引是月号减一

#严格四位年 UTC：恰好 3 位小数且以 Z 结尾，不收 0000 年
四位年瞬间正则=re.compile(
    r'^(?!0000)\d{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])'
    r'T(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d\.\d{3}Z$'
)
偏移瞬间正则=re.compile(
    r'^(?P<年>\d{4})-(?P<月>\d{2})-(?P<日>\d{2})'
    r'T(?P<时>\d{2}):(?P<分>\d{2}):(?P<秒>\d{2})'
    r'(?:\.(?P<小数>\d{1,3}))?'
    r'(?P<区>Z|(?P<符号>[+-])(?P<偏移时>\d{2}):(?P<偏移分>\d{2}))$'
)
本地日期正则=re.compile(r'^(?P<年>\d{4})-(?P<月>\d{2})-(?P<日>\d{2})$')
本地时刻正则=re.compile(
    r'^(?P<时>\d{2}):(?P<分>\d{2}):(?P<秒>\d{2})(?:\.(?P<小数>\d{1,3}))?$'
)
#UTC 或 IANA Area/Location。单段名、缩写和数字偏移都不收
区名正则=re.compile(r'^[A-Za-z][A-Za-z0-9_+.-]*(?:/[A-Za-z0-9_+.-]+)+\Z')
#与 Date.toISOString 同形，另收显式偏移
瞬间形态正则=re.compile(
    r'^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,3}))?(Z|[+-]\d{2}:\d{2})$'
)

区链接={}
主区名=set()
摘要到主区={}
区资料已读=False
文件摘要已建=False


@数据类(frozen=True)
class 本地日历时刻:
    '一次本地墙钟的年月日时分秒毫秒，月份和日期从 1 起算'
    年:int
    月:int
    日:int
    时:int
    分:int
    秒:int
    毫秒:int


class 瞬间工具:
    '公历与纪元互转、四位年与偏移瞬间文本、本地日历校验'
    @staticmethod
    def 向零除(被除数:int,除数:int)->int:
        'C 的整数除法向零截断。公历纪元换算沿用这套，不能用向负无穷的 //'
        商=abs(被除数)//除数
        if 被除数<0:
            return -商
        return 商

    @staticmethod
    def 公历到日序(年:int,月:int,日:int)->int:
        '公历日期到 Unix 日。1970-01-01 为 0，0 年与负年按 proleptic Gregorian'
        年数=年
        月数=月
        if 月数<=2:
            年数-=1
        if 年数>=0:
            纪元=年数//400
        else:
            纪元=瞬间工具.向零除(年数-399,400)
        纪元年=年数-纪元*400
        年日=(153*(月数+(9 if 月数>2 else -3))+2)//5+日-1
        纪元日=纪元年*365+纪元年//4-纪元年//100+年日
        return 纪元*146097+纪元日-719468

    @staticmethod
    def 日序转公历(日序:int)->tuple:
        'Unix 日转公历 (年,月,日)。与公历到日序互逆'
        移位=日序+719468
        if 移位>=0:
            纪元=移位//146097
        else:
            纪元=瞬间工具.向零除(移位-146096,146097)
        纪元日=移位-纪元*146097
        纪元年=(纪元日-纪元日//1460+纪元日//36524-纪元日//146096)//365
        年=纪元年+纪元*400
        年日=纪元日-(365*纪元年+纪元年//4-纪元年//100)
        月指针=(5*年日+2)//153
        日=年日-(153*月指针+2)//5+1
        月=月指针+(3 if 月指针<10 else -9)
        return (年+(1 if 月<=2 else 0),月,日)

    @staticmethod
    def 公历转纪元毫秒(年:int,月:int,日:int,时:int,分:int,秒:int,毫秒:int)->int:
        '公历字段按 UTC 解释成纪元毫秒。字段须已经是真实日期'
        return (
            瞬间工具.公历到日序(年,月,日)*日毫秒
            +时*3600000+分*60000+秒*1000+毫秒
        )

    @staticmethod
    def 纪元毫秒转公历(毫秒:int)->tuple:
        '纪元毫秒转 UTC 公历字段 (年,月,日,时,分,秒,毫秒)'
        日序,日内=divmod(毫秒,日毫秒)
        年,月,日=瞬间工具.日序转公历(日序)
        时,余数=divmod(日内,3600000)
        分,余数=divmod(余数,60000)
        秒,毫=divmod(余数,1000)
        return (年,月,日,时,分,秒,毫)

    @staticmethod
    def 是闰年(年:int)->bool:
        'proleptic Gregorian 闰年。400 的倍数是闰年，其余整百不是'
        if 年%4!=0:
            return False
        if 年%100!=0:
            return True
        return 年%400==0

    @staticmethod
    def 月长(年:int,月:int)->int:
        '该公历月的天数'
        if 月==2:
            if 瞬间工具.是闰年(年):
                return 29
            return 28
        if 月 in (4,6,9,11):
            return 30
        return 31

    @staticmethod
    def 是真实公历(年:int,月:int,日:int)->bool:
        '月日是否落在该年真实存在的一天里'
        if 月<1 or 月>12 or 日<1:
            return False
        return 日<=瞬间工具.月长(年,月)

    @staticmethod
    def 周一始星期(年:int,月:int,日:int)->int:
        '周一为 0、周日为 6。1970-01-01 是周四'
        return (瞬间工具.公历到日序(年,月,日)+3)%7

    @staticmethod
    def 加公历日(日期:tuple,天数:int)->tuple:
        '公历三元组加减天数'
        年,月,日=日期
        return 瞬间工具.日序转公历(瞬间工具.公历到日序(年,月,日)+天数)

    @staticmethod
    def 加公历月(日期:tuple,月数:int)->tuple:
        '公历三元组加减月份。目标月没有这一天时收到当月最后一天'
        年,月,日=日期
        总月=年*12+(月-1)+月数
        新年,月零=divmod(总月,12)
        新月=月零+1
        上限=瞬间工具.月长(新年,新月)
        if 日>上限:
            日=上限
        return (新年,新月,日)

    @staticmethod
    def 加公历年(日期:tuple,年数:int)->tuple:
        '公历三元组加减年份。2 月 29 日加到平年时收到 2 月 28 日'
        return 瞬间工具.加公历月(日期,年数*12)

    @staticmethod
    def 是否四位年瞬间(毫秒:object)->bool:
        '毫秒是否为四位年范围内的整数纪元'
        if isinstance(毫秒,bool) or not isinstance(毫秒,int):
            return False
        return 四位年下界毫秒<=毫秒<=四位年上界毫秒

    @staticmethod
    def 格式化四位年瞬间(毫秒:object)->str|None:
        '纪元毫秒写成恰好 3 位小数的 Z 结尾文本。范围外返回 None'
        if not 瞬间工具.是否四位年瞬间(毫秒):
            return None
        年,月,日,时,分,秒,毫=瞬间工具.纪元毫秒转公历(毫秒)
        return (
            f'{年:04d}-{月:02d}-{日:02d}T'
            f'{时:02d}:{分:02d}:{秒:02d}.{毫:03d}Z'
        )

    @staticmethod
    def 小数到毫秒(文本:str|None)->int:
        '1 到 3 位小数秒补成毫秒。缺省是 0'
        if 文本 is None:
            return 0
        return int(文本.ljust(3,'0'))

    @staticmethod
    def 解析四位年瞬间(文本:object)->int:
        '规范四位年 UTC 瞬间文本转纪元毫秒'
        if not isinstance(文本,str) or 四位年瞬间正则.fullmatch(文本) is None:
            raise 瞬间格式错误('不是规范四位年 UTC 瞬间')
        年=int(文本[0:4])
        月=int(文本[5:7])
        日=int(文本[8:10])
        时=int(文本[11:13])
        分=int(文本[14:16])
        秒=int(文本[17:19])
        毫秒=int(文本[20:23])
        if not 瞬间工具.是真实公历(年,月,日):
            raise 瞬间格式错误('不是真实公历日期')
        毫秒值=瞬间工具.公历转纪元毫秒(年,月,日,时,分,秒,毫秒)
        if 瞬间工具.格式化四位年瞬间(毫秒值)!=文本:
            raise 瞬间格式错误('不是真实公历日期')
        return 毫秒值

    @staticmethod
    def 解析偏移瞬间(文本:object)->int:
        '带 Z 或 ±HH:MM 的 RFC 3339 瞬间转纪元毫秒。负零偏移不收'
        if not isinstance(文本,str):
            raise 瞬间格式错误('不是 RFC 3339 瞬间')
        匹配=偏移瞬间正则.fullmatch(文本)
        if 匹配 is None:
            raise 瞬间格式错误('不是 RFC 3339 瞬间')
        年=int(匹配.group('年'))
        月=int(匹配.group('月'))
        日=int(匹配.group('日'))
        时=int(匹配.group('时'))
        分=int(匹配.group('分'))
        秒=int(匹配.group('秒'))
        毫秒=瞬间工具.小数到毫秒(匹配.group('小数'))
        if 年==0 or 时>23 or 分>59 or 秒>59:
            raise 瞬间格式错误('瞬间字段超出范围')
        if not 瞬间工具.是真实公历(年,月,日):
            raise 瞬间格式错误('不是真实公历日期')
        本地纪元=瞬间工具.公历转纪元毫秒(年,月,日,时,分,秒,毫秒)
        if 匹配.group('区')=='Z':
            return 本地纪元
        偏移时=int(匹配.group('偏移时'))
        偏移分=int(匹配.group('偏移分'))
        #RFC 3339 不把 -00:00 当成 +00:00
        if 偏移时>23 or 偏移分>59 or (
                匹配.group('符号')=='-' and 偏移时==0 and 偏移分==0):
            raise 瞬间格式错误('数字偏移不可用')
        方向=1 if 匹配.group('符号')=='+' else -1
        return 本地纪元-方向*(偏移时*60+偏移分)*60000

    @staticmethod
    def 解析本地日历(日期文本:object,时刻文本:object)->本地日历时刻:
        '分开的日期和时间文本转本地日历。0 年、越界钟点和不存在的日期都拒绝'
        if not isinstance(日期文本,str) or not isinstance(时刻文本,str):
            raise 日历格式错误('本地日历格式不对')
        日期匹配=本地日期正则.fullmatch(日期文本)
        时刻匹配=本地时刻正则.fullmatch(时刻文本)
        if 日期匹配 is None or 时刻匹配 is None:
            raise 日历格式错误('本地日历格式不对')
        年=int(日期匹配.group('年'))
        月=int(日期匹配.group('月'))
        日=int(日期匹配.group('日'))
        时=int(时刻匹配.group('时'))
        分=int(时刻匹配.group('分'))
        秒=int(时刻匹配.group('秒'))
        毫秒=瞬间工具.小数到毫秒(时刻匹配.group('小数'))
        if 年==0 or 时>23 or 分>59 or 秒>59:
            raise 日历格式错误('本地日历字段超出范围')
        if not 瞬间工具.是真实公历(年,月,日):
            raise 日历格式错误('不是真实公历日期')
        return 本地日历时刻(年,月,日,时,分,秒,毫秒)

    @staticmethod
    def 解析瞬间(文本:object)->int|None:
        'ISO 文本转纪元毫秒。认 Z 与 ±HH:MM 偏移，其余形态返回 None'
        if not isinstance(文本,str):
            return None
        匹配=瞬间形态正则.match(文本)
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
            偏移=时区类(
                符号*时间差(
                    hours=int(偏移文本[1:3]),minutes=int(偏移文本[4:6]),
                ),
            )
        try:
            时刻=日期时间(年,月,日,时,分,秒,毫秒*1000,tzinfo=偏移)
        except ValueError:#月日越界时 datetime 拒绝构造
            return None
        return int(时刻.timestamp()*1000)

    @staticmethod
    def 时间差毫秒(差:时间差)->int:
        'timedelta 转毫秒。负偏移会被规范成负天数加正秒数'
        return 差.days*日毫秒+差.seconds*1000+差.microseconds//1000

    @staticmethod
    def 纪元转协调日期(毫秒:int)->日期时间:
        '四位年范围内的纪元毫秒转带 UTC 的 datetime。不用 fromtimestamp'
        年,月,日,时,分,秒,毫=瞬间工具.纪元毫秒转公历(毫秒)
        return 日期时间(年,月,日,时,分,秒,毫*1000,tzinfo=时区类.utc)

    @staticmethod
    def 校验日历字段(时刻:本地日历时刻):
        '本地日历的钟点和月日是否真实。年份允许 datetime 装不下的 0 年'
        if 时刻.时<0 or 时刻.时>23 or 时刻.分<0 or 时刻.分>59:
            raise 日历格式错误('本地日历字段超出范围')
        if 时刻.秒<0 or 时刻.秒>59 or 时刻.毫秒<0 or 时刻.毫秒>999:
            raise 日历格式错误('本地日历字段超出范围')
        if not 瞬间工具.是真实公历(时刻.年,时刻.月,时刻.日):
            raise 日历格式错误('不是真实公历日期')

    @staticmethod
    def 解析本地瞬间(时刻:object,时区:str)->int|None:
        '墙钟换成纪元毫秒。夏令时缺口返回 None，重叠用 fold=0 取较早瞬间'
        if not isinstance(时刻,本地日历时刻):
            raise 日历格式错误('需要本地日历时刻')
        瞬间工具.校验日历字段(时刻)
        年=时刻.年
        月=时刻.月
        日=时刻.日
        时=时刻.时
        分=时刻.分
        秒=时刻.秒
        毫秒=时刻.毫秒
        墙=瞬间工具.公历转纪元毫秒(年,月,日,时,分,秒,毫秒)
        if 1<=年<=9999:
            区=时区工具.取区(时区)
            try:
                本地=日期时间(
                    年,月,日,时,分,秒,毫秒*1000,tzinfo=区,fold=0,
                )
            except ValueError as 错误:
                raise 日历格式错误('本地日历无法表示') from 错误
            偏移=本地.utcoffset()
            if 偏移 is None:
                raise 时区非法错误('时区没有偏移')
            偏移毫秒=瞬间工具.时间差毫秒(偏移)
        else:
            #datetime 装不下的年份没有 fold，只能拿边界上的偏移做往返
            偏移毫秒=时区工具.时区偏移毫秒(时区,墙)
        瞬间=墙-偏移毫秒
        实偏移=时区工具.时区偏移毫秒(时区,瞬间)
        回看=瞬间工具.纪元毫秒转公历(瞬间+实偏移)
        if 回看!=(年,月,日,时,分,秒,毫秒):
            return None
        return 瞬间


class 时区工具:
    'IANA 区名解析、偏移换算与本机时区。未知区名抛时区非法错误，取区失败回退本机'
    @staticmethod
    def 取区(时区名:str)->object:
        'UTC 用固定零偏移，其余交给 ZoneInfo'
        if 时区名=='UTC':
            return 时区类.utc
        try:
            return 区时(时区名)
        except (时区未找到,ValueError) as 错误:
            raise 时区非法错误('时区无法解析') from 错误

    @staticmethod
    def 时区偏移毫秒(时区名:str,纪元毫秒:int)->int:
        '该瞬间的时区偏移毫秒。探针超出 datetime 年界时夹到四位年边界'
        区=时区工具.取区(时区名)
        探针=纪元毫秒
        if 探针<四位年下界毫秒:
            探针=四位年下界毫秒
        elif 探针>四位年上界毫秒:
            探针=四位年上界毫秒
        本地=瞬间工具.纪元转协调日期(探针).astimezone(区)
        偏移=本地.utcoffset()
        if 偏移 is None:
            raise 时区非法错误('时区没有偏移')
        return 瞬间工具.时间差毫秒(偏移)

    @staticmethod
    def 本地时刻(毫秒:int|float,时区:object=None)->日期时间:
        '纪元毫秒换算到目标时区的时刻'
        return 日期时间.fromtimestamp(毫秒/1000,时区类.utc).astimezone(
            时区工具.区时于(时区),
        )

    @staticmethod
    def 区时于(时区:object)->object:
        '规范化区的时区对象。未知区名或空值回退本机时区'
        if isinstance(时区,str) and 时区!='':
            try:
                return 区时(时区)
            except (时区未找到,ValueError,KeyError,OSError):
                pass
        return 日期时间.now(时区类.utc).astimezone().tzinfo

    @staticmethod
    def 时区偏移分钟(时区:object,毫秒:int|None=None)->int|None:
        '该瞬间在目标时区的 UTC 偏移分钟。算不出返回 None'
        if 毫秒 is None:
            毫秒=int(time.time()*1000)
        try:
            偏移=时区工具.本地时刻(毫秒,时区).utcoffset()
        except (OverflowError,OSError,ValueError):
            return None
        if 偏移 is None:
            return None
        return int(偏移.total_seconds()//60)

    @staticmethod
    def 时区标签(时区:object,毫秒:int|None=None)->str:
        'UTC 偏移加区名。UTC 本身只写偏移，其余附区名'
        if not isinstance(时区,str) or 时区=='':
            时区=时区工具.本机时区名()
        分钟=时区工具.时区偏移分钟(时区,毫秒)
        if 分钟 is None:
            return 时区
        绝对=abs(分钟)
        偏移='UTC'+('-' if 分钟<0 else '+')+str(绝对//60).zfill(2)+':'+str(绝对%60).zfill(2)
        if 时区=='UTC':
            return 偏移
        return 偏移+' · '+时区

    @staticmethod
    def 本机时区名()->str:
        '进程所在时区的 IANA 名。系统不给规范名时回退 UTC'
        键=getattr(日期时间.now(时区类.utc).astimezone().tzinfo,'key',None)
        if isinstance(键,str) and 键!='':
            return 键
        return 'UTC'

    @staticmethod
    def 时区清单()->list:
        '可选的 IANA 区名，UTC 在前'
        名单=sorted(全部区名())
        return ['UTC']+[项 for 项 in 名单 if 项!='UTC']

    @staticmethod
    def 规范化客户端时区(时区名:object)->str|None:
        '校验调用方上报的 IANA 时区。存进记录的必须是规范名，别名和规范名对不上就不能收'
        if (
                not isinstance(时区名,str) or len(时区名)==0
                or 时区名!=时区名.strip()
                or (时区名!='UTC' and not 区名正则.fullmatch(时区名))):
            return None
        try:
            规范=区时(时区名).key
        except 时区未找到:
            return None
        if 规范!='UTC' and not 区名正则.fullmatch(规范):#ZoneInfo 给出的规范名仍须符合浏览器区形态
            return None
        return 规范

    @staticmethod
    def 规范化时区(值:object)->str:
        '校验并收成 UTC 或 IANA Area/Location 规范名'
        if not isinstance(值,str):
            raise 时区非法错误('时区名不是字符串')
        if len(值)==0:
            raise 时区非法错误('时区名为空')
        if 值.strip()!=值:
            raise 时区非法错误('时区名带有首尾空白')
        if 值!='UTC' and 区名正则.fullmatch(值) is None:
            raise 时区非法错误('时区名不是 UTC 或 Area/Location')
        时区工具.取区(值)
        规范=时区工具.规范区名(值)
        if 规范!='UTC' and 区名正则.fullmatch(规范) is None:
            raise 时区非法错误('时区规范名不是 Area/Location')
        时区工具.取区(规范)
        return 规范

    @staticmethod
    def 读文本(路径:str)->str:
        '读取时区数据文本'
        文件=open(路径,'r',encoding='utf-8')
        try:
            return 文件.read()
        finally:
            文件.close()

    @staticmethod
    def 读字节(路径:str)->bytes:
        '读取时区文件字节，用来识别内容相同的别名'
        文件=open(路径,'rb')
        try:
            return 文件.read()
        finally:
            文件.close()

    @staticmethod
    def 区文件(根:str,名称:str)->str|None:
        '在一个时区目录下找区文件'
        路径=os.path.join(根,*名称.split('/'))
        if os.path.isfile(路径):
            return 路径
        return None

    @staticmethod
    def 记链接(源:str,目标:str):
        '登记一条 IANA Link。ZoneInfo.key 不会把别名收成规范名'
        if 源!=目标:
            区链接[源]=目标

    @staticmethod
    def 读链接文件(路径:str):
        'tzdata.zi 的 L 行和 backward 的 Link 行'
        for 行 in 时区工具.读文本(路径).splitlines():
            段=行.split()
            if len(段)<3:
                continue
            if 段[0] in ('L','Link'):
                时区工具.记链接(段[2],段[1])

    @staticmethod
    def 读区表(路径:str):
        'zone.tab / zone1970.tab 的第三列是主区名'
        for 行 in 时区工具.读文本(路径).splitlines():
            if 行.startswith('#') or 行.strip()=='':
                continue
            段=行.split('\t')
            if len(段)>=3 and 段[2]!='':
                主区名.add(段[2])

    @staticmethod
    def 确保区资料():
        '从时区目录收集链接和主区名。目录里没有这些文件时保持为空'
        global 区资料已读
        if 区资料已读:
            return
        区资料已读=True
        for 根 in 时区路径:
            if not os.path.isdir(根):
                continue
            for 名 in ('tzdata.zi','backward'):
                路径=os.path.join(根,名)
                if os.path.isfile(路径):
                    时区工具.读链接文件(路径)
            for 名 in ('zone.tab','zone1970.tab'):
                路径=os.path.join(根,名)
                if os.path.isfile(路径):
                    时区工具.读区表(路径)
        已解析=[]
        for 目标 in 区链接.values():
            已解析.append(时区工具.追链接(目标))
        for 名称 in 已解析:
            主区名.add(名称)

    @staticmethod
    def 找区字节(名称:str)->bytes|None:
        '在时区目录里读取这个区名对应的文件'
        for 根 in 时区路径:
            if not os.path.isdir(根):
                continue
            路径=时区工具.区文件(根,名称)
            if 路径 is not None:
                return 时区工具.读字节(路径)
        return None

    @staticmethod
    def 确保文件摘要():
        '主区文件按内容归并。别名文件通常是主区的一份拷贝'
        global 文件摘要已建
        if 文件摘要已建:
            return
        文件摘要已建=True
        时区工具.确保区资料()
        for 名称 in 主区名:
            数据=时区工具.找区字节(名称)
            if 数据 is None:
                continue
            摘要到主区.setdefault(hash(数据),[]).append(名称)

    @staticmethod
    def 按文件找主区(名称:str)->str|None:
        '内容只和唯一一个主区相同的别名，返回那个主区'
        时区工具.确保文件摘要()
        数据=时区工具.找区字节(名称)
        if 数据 is None:
            return None
        命中=摘要到主区.get(hash(数据))
        if 命中 is None or len(命中)!=1:
            return None
        return 命中[0]

    @staticmethod
    def 收束协调时(名称:str)->str:
        'ICU 把 Etc/UTC 一组收成 UTC。产品记录里的零偏移区也只写 UTC'
        if 名称 in 协调时别名:
            return 'UTC'
        return 名称

    @staticmethod
    def 追链接(名称:str)->str:
        '沿着 Link 走到不再是别名的那个名字'
        当前=名称
        见过=[]
        while 当前 in 区链接 and 当前 not in 见过:
            见过.append(当前)
            当前=区链接[当前]
        return 当前

    @staticmethod
    def 规范区名(名称:str)->str:
        '别名换成 IANA 链接目标。没有链接表时，文件内容只命中一个主区也算'
        if 名称=='UTC':
            return 'UTC'
        时区工具.确保区资料()
        当前=时区工具.收束协调时(时区工具.追链接(名称))
        if 当前!=名称:
            return 当前
        if 名称 in 主区名:
            return 名称
        if len(主区名)==0 and len(区链接)==0:
            return 名称
        规范=时区工具.按文件找主区(名称)
        if 规范 is None:
            if len(主区名)==0:
                return 名称
            raise 时区非法错误('时区别名没有唯一的规范名')
        return 时区工具.收束协调时(规范)


class 时间文本工具:
    '本地时刻与瞬间的展示文本。时钟两位，秒为 0 或未给时省略'
    @staticmethod
    def 时钟文本(小时:int,分钟:int,秒:int|None=None)->str:
        '两位时钟。秒为 0 或未给时省略秒'
        文=str(小时).zfill(2)+':'+str(分钟).zfill(2)
        if 秒 is not None and 秒!=0:
            文=文+':'+str(秒).zfill(2)
        return 文

    @staticmethod
    def 月日文本(毫秒:int,时区:object=None)->str:
        '同一年内显示月日与时分'
        时刻=时区工具.本地时刻(毫秒,时区)
        return (
            str(时刻.month)+'月'+str(时刻.day)+'日 '
            +时间文本工具.时钟文本(时刻.hour,时刻.minute)
        )

    @staticmethod
    def 年月日时刻文本(毫秒:int,时区:object=None)->str:
        '带年份的月日与时分'
        时刻=时区工具.本地时刻(毫秒,时区)
        return (
            str(时刻.year)+'年'+str(时刻.month)+'月'+str(时刻.day)+'日 '
            +时间文本工具.时钟文本(时刻.hour,时刻.minute)
        )

    @staticmethod
    def 年月日时分秒文本(毫秒:int,时区:object=None)->str:
        '带年份、时分与秒。工具详情与时间字段用'
        时刻=时区工具.本地时刻(毫秒,时区)
        return (
            str(时刻.year)+'年'+str(时刻.month)+'月'+str(时刻.day)+'日 '
            +时间文本工具.时钟文本(时刻.hour,时刻.minute,时刻.second)
        )

    @staticmethod
    def 毫秒转Z结尾文本(毫秒:int)->str:
        '纪元毫秒转成 YYYY-MM-DDTHH:MM:SS.mmmZ 的 UTC 文本。与 JavaScript Date.toISOString 对齐'
        时刻=日期时间.fromtimestamp(毫秒/1000,时区类.utc)
        return 时刻.strftime('%Y-%m-%dT%H:%M:%S.')+f'{时刻.microsecond//1000:03d}Z'
