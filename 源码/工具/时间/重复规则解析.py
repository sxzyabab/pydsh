'''重复规则的语法、组合、代价和准备。枚举在重复规则.py。'''
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类,replace as 替换

lazy from .异常 import (
    时区非法错误,
    规则密度错误,
    规则时区错误,
    规则语法错误,
)
lazy from .瞬间 import (
    四位年上界毫秒,
    瞬间工具,
    时区工具,
    本地日历时刻,
    日毫秒,
)


最大次数=1000
最大周期候选=10080#一周的每一分钟
最大位置数=31
最小规则年=100#rrule 会把 0000 到 0099 读成 1900 到 1999
末墙=瞬间工具.公历转纪元毫秒(9999,12,31,23,59,59,0)
圈毫秒=146097*日毫秒#400 个格里高利年
周期个数={
    'MINUTELY':210379680,
    'HOURLY':3506328,
    'DAILY':146097,
    'WEEKLY':20871,
    'MONTHLY':4800,
    'YEARLY':400,
}
周名=('MO','TU','WE','TH','FR','SA','SU')
支持部件=(
    'FREQ','INTERVAL','COUNT','UNTIL','WKST','BYSECOND','BYMINUTE',
    'BYHOUR','BYDAY','BYMONTHDAY','BYYEARDAY','BYWEEKNO','BYMONTH','BYSETPOS',
)
整数范围={
    'BYSECOND':(0,59),
    'BYMINUTE':(0,59),
    'BYHOUR':(0,23),
    'BYMONTHDAY':(-31,31),
    'BYYEARDAY':(-366,366),
    'BYWEEKNO':(-53,53),
    'BYMONTH':(1,12),
    'BYSETPOS':(-366,366),
}

起点协调正则=re.compile(r'^DTSTART:\d{8}T\d{6}Z$')
起点时区正则=re.compile(r'^DTSTART;TZID=[^:;]+:\d{8}T\d{6}$')
直到正则=re.compile(r'^\d{8}T\d{6}Z$')
无符号整数正则=re.compile(r'^\d+$')
有符号整数正则=re.compile(r'^[+-]?\d+$')
周几正则=re.compile(
    r'^(?:(?P<序数>[+-]?(?:[1-9]|[1-4]\d|5[0-3]))?)'
    r'(?P<周>MO|TU|WE|TH|FR|SA|SU)$'
)


@数据类(frozen=True)
class 规则数值:
    '''RRULE 的数值部件。字段按 RRULE 部件顺序排列，构造时的求值顺序
    因此与报错先后一致：同时写错多个部件时，先报的就是这里靠前的那个'''
    秒表:tuple|None=None
    分表:tuple|None=None
    时表:tuple|None=None
    月日表:tuple|None=None
    年日表:tuple|None=None
    周号表:tuple|None=None
    月表:tuple|None=None
    位置表:tuple|None=None

    @classmethod
    def 从部件(类,部件:dict)->规则数值:
        '把 RRULE 文本里出现的数值部件收成表。缺席的部件留在 None，表示不限制'
        return 类(
            秒表=类.读一个('BYSECOND',部件),
            分表=类.读一个('BYMINUTE',部件),
            时表=类.读一个('BYHOUR',部件),
            月日表=类.读一个('BYMONTHDAY',部件),
            年日表=类.读一个('BYYEARDAY',部件),
            周号表=类.读一个('BYWEEKNO',部件),
            月表=类.读一个('BYMONTH',部件),
            位置表=类.读一个('BYSETPOS',部件),
        )

    @staticmethod
    def 读一个(键:str,部件:dict)->tuple|None:
        '这个部件缺席时返回 None，出现时按整数表解析'
        if 键 not in 部件:
            return None
        return 重复规则解析工具.解析整数表(键,部件[键])

    def 含有数值部件(自身)->bool:
        '是否给出了任意一个数值部件。判断用具体字段，不按字符串键查'
        return (
            自身.秒表 is not None or 自身.分表 is not None
            or 自身.时表 is not None or 自身.月日表 is not None
            or 自身.年日表 is not None or 自身.周号表 is not None
            or 自身.月表 is not None or 自身.位置表 is not None
        )

    def 部件数(自身)->int:
        '给出了几个数值部件'
        计数=0
        for 值表 in (
                自身.秒表,自身.分表,自身.时表,自身.月日表,
                自身.年日表,自身.周号表,自身.月表,自身.位置表):
            if 值表 is not None:
                计数+=1
        return 计数


@数据类(frozen=True)
class 重复准备:
    '校验之后供枚举使用的规则。表达式仍是原来的两行，不含补上的默认部件'
    规范文本:str
    时区:str
    起始墙:int
    频率:str
    间隔:int
    周始:int
    次数:int|None
    上限:int
    小时表:tuple
    分钟表:tuple
    秒表:tuple
    月表:tuple|None
    月日表:tuple|None
    年日表:tuple|None
    周号表:tuple|None
    周几表:tuple|None
    位置表:tuple|None
    无效上限:int
    末墙:int


class 重复规则解析工具:
    'RRULE 两行文本的语法、组合与代价校验，产出枚举用的重复准备'
    @staticmethod
    def 最大公约数(左:int,右:int)->int:
        '两个正整数的最大公约数'
        while 右!=0:
            左,右=右,左%右
        return 左

    @staticmethod
    def 重复行(文本:object)->tuple:
        '收成去掉首尾空白、按行 trim 后的 DTSTART 与 RRULE'
        if not isinstance(文本,str):
            raise 规则语法错误('重复规则必须是一行 DTSTART 再加一行 RRULE')
        行=[]
        for 原始 in 文本.replace('\r\n','\n').strip().split('\n'):
            段=原始.strip()
            if 段!='':
                行.append(段)
        if (
                len(行)!=2 or not 行[0].startswith('DTSTART')
                or not 行[1].startswith('RRULE:')):
            raise 规则语法错误('重复规则必须是一行 DTSTART 再加一行 RRULE')
        return 行[0],行[1]

    @staticmethod
    def 基本时刻(字段名:str,文本:str)->int:
        'YYYYMMDDTHHMMSS 按 UTC 墙钟读成纪元毫秒。年份从 0100 起'
        年=int(文本[0:4])
        月=int(文本[4:6])
        日=int(文本[6:8])
        时=int(文本[9:11])
        分=int(文本[11:13])
        秒=int(文本[13:15])
        if 年<最小规则年 or 时>23 or 分>59 or 秒>59 or not 瞬间工具.是真实公历(年,月,日):
            raise 规则语法错误(
                f'{字段名} 必须是 0100 到 9999 年里真实存在的日期和时间',
            )
        return 瞬间工具.公历转纪元毫秒(年,月,日,时,分,秒,0)

    @staticmethod
    def 解析起点(行:str)->tuple:
        'DTSTART 的规范时区，以及按 UTC 形状保存的墙钟'
        if 起点协调正则.fullmatch(行):
            return 'UTC',重复规则解析工具.基本时刻('DTSTART',行[-16:-1])
        if 起点时区正则.fullmatch(行) is None:
            raise 规则语法错误('DTSTART 必须是带 Z 的 UTC，或带 TZID 的本地时间')
        区名=行[len('DTSTART;TZID='):-16]
        try:
            规范=时区工具.规范化时区(区名)
        except 时区非法错误 as 错误:
            raise 规则时区错误(
                'TZID 必须是 UTC 或有效的 IANA Area/Location 名称',
            ) from 错误
        return 规范,重复规则解析工具.基本时刻('DTSTART',行[-15:])

    @staticmethod
    def 规则部件(行:str)->dict:
        'RRULE 行拆成字段。重复字段和空值都拒绝'
        部件={}
        for 片段 in 行[len('RRULE:'):].split(';'):
            位置=片段.find('=')
            键=片段[:位置]
            值=片段[位置+1:]
            if 位置<=0 or len(值)==0 or 键 in 部件:
                raise 规则语法错误('RRULE 字段必须非空且唯一')
            if 键 not in 支持部件:
                raise 规则语法错误(
                    'RRULE 只支持 FREQ、INTERVAL、COUNT、UNTIL、WKST、'
                    'BYSECOND、BYMINUTE、BYHOUR、BYDAY、BYMONTHDAY、'
                    'BYYEARDAY、BYWEEKNO、BYMONTH、BYSETPOS',
                )
            部件[键]=值
        return 部件

    @staticmethod
    def 读频率(文本:str|None)->str:
        'SECONDLY 因为间隔不足 60 秒而按密度拒绝'
        if 文本 is None:
            raise 规则语法错误('RRULE 必须包含 FREQ')
        if 文本=='SECONDLY':
            raise 规则密度错误('不支持 FREQ=SECONDLY，相邻发生至少间隔 60 秒')
        if 文本 not in 周期个数:
            raise 规则语法错误(
                'FREQ 必须是 MINUTELY、HOURLY、DAILY、WEEKLY、MONTHLY 或 YEARLY',
            )
        return 文本

    @staticmethod
    def 读正整数(文本:str|None,上限:int|None,消息:str)->int|None:
        '缺省返回 None。有值时必须是正整数；上限为 None 时不设上界'
        if 文本 is None:
            return None
        if 无符号整数正则.fullmatch(文本) is None:
            raise 规则语法错误(消息)
        值=int(文本)
        if 值<1 or (上限 is not None and 值>上限):
            raise 规则语法错误(消息)
        return 值

    @staticmethod
    def 读直到(文本:str|None)->int|None:
        'UNTIL 是绝对 UTC 瞬间，不是墙钟'
        if 文本 is None:
            return None
        if 直到正则.fullmatch(文本) is None:
            raise 规则语法错误('UNTIL 必须是以 Z 结尾的绝对 UTC 时间')
        return 重复规则解析工具.基本时刻('UNTIL',文本[:-1])

    @staticmethod
    def 读周始(文本:str|None)->int:
        '缺省周一。返回 0 到 6，周一为 0'
        if 文本 is None:
            return 0
        if 文本 not in 周名:
            raise 规则语法错误('WKST 必须是 MO、TU、WE、TH、FR、SA 或 SU')
        return 周名.index(文本)

    @staticmethod
    def 解析整数表(键:str,文本:str)->tuple:
        '数值 BY 列表。带负号的范围不收 0，重复值拒绝'
        下界,上界=整数范围[键]
        有符号=下界<0
        值表=[]
        for 片段 in 文本.split(','):
            if 有符号:
                合法=有符号整数正则.fullmatch(片段) is not None
            else:
                合法=无符号整数正则.fullmatch(片段) is not None
            值=int(片段) if 合法 else None
            if not 合法 or 值<下界 or 值>上界 or (有符号 and 值==0):
                if 有符号:
                    raise 规则语法错误(
                        f'{键} 的值必须是 {下界} 到 {上界} 的整数，且不能为 0',
                    )
                raise 规则语法错误(f'{键} 的值必须是 {下界} 到 {上界} 的整数')
            值表.append(值)
        if len(set(值表))!=len(值表):
            raise 规则语法错误(f'{键} 的值必须唯一')
        return tuple(值表)

    @staticmethod
    def 解析周几(文本:str|None)->tuple:
        'BYDAY。+2TU 和 2TU 是同一个选择。返回选择表和序数个数'
        if 文本 is None:
            return None,0
        选择=[]
        见过=set()
        序数个数=0
        for 片段 in 文本.split(','):
            匹配=周几正则.fullmatch(片段)
            if 匹配 is None:
                raise 规则语法错误('BYDAY 含有无效的星期选择')
            序文本=匹配.group('序数')
            周=匹配.group('周')
            if 序文本 is None or 序文本=='':
                序数=None
                键='0'+周
            else:
                序数=int(序文本)
                序数个数+=1
                键=str(序数)+周
            if 键 in 见过:
                raise 规则语法错误('BYDAY 的值必须唯一')
            见过.add(键)
            选择.append((序数,周名.index(周)))
        return tuple(选择),序数个数

    @staticmethod
    def 校验组合(频率:str,数值:规则数值,周几:tuple|None,序数个数:int,次数:int|None,直到:int|None):
        'RFC 禁止的组合，以及会把发生间隔压到 60 秒以内的组合'
        if 次数 is not None and 直到 is not None:
            raise 规则语法错误('RRULE 不能同时包含 COUNT 和 UNTIL')
        秒数=1 if 数值.秒表 is None else len(数值.秒表)
        if 秒数>1:
            raise 规则密度错误('BYSECOND 只能有一个值，相邻发生至少间隔 60 秒')
        if 频率 in ('MINUTELY','HOURLY') and (数值.含有数值部件() or 周几 is not None):
            raise 规则语法错误(
                f'FREQ={频率} 不支持 BY 部件，'
                '请改用 FREQ=DAILY 或 FREQ=WEEKLY，并写上 BYHOUR 和 BYMINUTE',
            )
        if 数值.周号表 is not None and 频率!='YEARLY':
            raise 规则语法错误('BYWEEKNO 需要 FREQ=YEARLY')
        if 数值.年日表 is not None and 频率!='YEARLY':
            raise 规则语法错误('BYYEARDAY 需要 FREQ=YEARLY')
        if 数值.月日表 is not None and 频率 not in ('MONTHLY','YEARLY'):
            raise 规则语法错误('BYMONTHDAY 需要 FREQ=MONTHLY 或 FREQ=YEARLY')
        if 序数个数>0 and 频率 not in ('MONTHLY','YEARLY'):
            raise 规则语法错误('BYDAY 序数需要 FREQ=MONTHLY 或 FREQ=YEARLY')
        if 序数个数>0 and 数值.周号表 is not None:
            raise 规则语法错误('BYDAY 序数不能和 BYWEEKNO 一起用')
        if 数值.位置表 is not None and 数值.部件数()==1 and 周几 is None:
            raise 规则语法错误('BYSETPOS 还需要另一个 BY 部件')

    @staticmethod
    def 表长(值表:tuple|None)->int|None:
        '没有这个列表时返回 None，表示不限制'
        if 值表 is None:
            return None
        return len(值表)

    @staticmethod
    def 乘有限(左:int|None,右:int|None)->int|None:
        '任一端不限制时，乘积也不限制'
        if 左 is None or 右 is None:
            return None
        return 左*右

    @staticmethod
    def 有限最小(各项:tuple)->int|None:
        '跳过不限制的项，取其余的最小值'
        结果=None
        for 项 in 各项:
            if 项 is None:
                continue
            if 结果 is None or 项<结果:
                结果=项
        return 结果

    @staticmethod
    def 周几日上界(周几:tuple|None,每个:int)->int|None:
        '序数项最多一天，普通星期项在范围内最多出现每个那么多天'
        if 周几 is None:
            return None
        条目,序数个数=周几
        return 序数个数+每个*(条目-序数个数)

    @staticmethod
    def 周期日上界(频率:str,数值:规则数值,周几:tuple|None)->int|None:
        '一个频率周期最多能选出多少天。这是上界，不是精确个数'
        if 频率 in ('MINUTELY','HOURLY','DAILY'):
            return 1
        if 频率=='WEEKLY':
            return 重复规则解析工具.有限最小(
                (7,重复规则解析工具.周几日上界(周几,1)),
            )
        if 频率=='MONTHLY':
            return 重复规则解析工具.有限最小((
                31,
                重复规则解析工具.表长(数值.月日表),
                重复规则解析工具.周几日上界(周几,5),
            ))
        月数=重复规则解析工具.表长(数值.月表)
        if 月数 is None:
            return 重复规则解析工具.有限最小((
                366,
                重复规则解析工具.表长(数值.年日表),
                重复规则解析工具.乘有限(
                    12,重复规则解析工具.表长(数值.月日表),
                ),
                重复规则解析工具.乘有限(
                    9,重复规则解析工具.表长(数值.周号表),
                ),
                重复规则解析工具.周几日上界(周几,53),
            ))
        return 重复规则解析工具.有限最小((
            31*月数,
            重复规则解析工具.表长(数值.年日表),
            重复规则解析工具.乘有限(
                月数,重复规则解析工具.表长(数值.月日表),
            ),
            重复规则解析工具.乘有限(
                9,重复规则解析工具.表长(数值.周号表),
            ),
            重复规则解析工具.乘有限(
                月数,重复规则解析工具.周几日上界(周几,5),
            ),
        ))

    @staticmethod
    def 周几统计(周几:tuple|None)->tuple|None:
        '条目数和其中带序数的个数'
        if 周几 is None:
            return None
        序数个数=0
        for 序数,周 in 周几:
            if 序数 is not None:
                序数个数+=1
        return (len(周几),序数个数)

    @staticmethod
    def 校验代价(频率:str,数值:规则数值,周几:tuple|None,拒绝无效位置:bool):
        '一个周期的候选次数不得超过一周的分钟数，BYSETPOS 也不得超过这个上界'
        时刻数=1
        for 值表 in (数值.时表,数值.分表,数值.秒表):
            if 值表 is not None:
                时刻数*=len(值表)
        候选=重复规则解析工具.周期日上界(
            频率,数值,重复规则解析工具.周几统计(周几),
        )*时刻数
        if 候选>最大周期候选:
            raise 规则密度错误(
                f'这个 RRULE 的一个频率周期最多有 {候选} 次发生，'
                f'上限是 {最大周期候选}',
            )
        位置=数值.位置表
        if 位置 is None:
            位置=()
        if 拒绝无效位置 and 候选==1 and len(位置)>0:
            raise 规则语法错误(
                f'BYSETPOS 不起作用，因为 FREQ={频率} 的一个周期最多只有 1 次发生。'
                'BYSETPOS 是在一个周期的多次发生里做选择，例如 '
                'FREQ=MONTHLY;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-1 '
                '选择每月最后一个工作日',
            )
        if len(位置)>最大位置数:
            raise 规则语法错误(f'BYSETPOS 最多 {最大位置数} 个值')
        for 项 in 位置:
            if abs(项)>候选:
                raise 规则语法错误(
                    f'BYSETPOS 的值必须在 1 到 {候选} 或 -{候选} 到 -1 之间，'
                    f'这个 RRULE 的一个频率周期最多有 {候选} 次发生',
                )

    @staticmethod
    def 套用默认(频率:str,数值:规则数值,周几:tuple|None,起始墙:int)->tuple:
        'DAILY 及以上省略的时间，以及没有日期部件时的日、星期、月，改从 DTSTART 补'
        if 频率 in ('MINUTELY','HOURLY'):
            return 数值,周几
        字段=瞬间工具.纪元毫秒转公历(起始墙)
        年,月,日,时,分,秒=字段[0],字段[1],字段[2],字段[3],字段[4],字段[5]
        时表=数值.时表 if 数值.时表 is not None else (时,)
        分表=数值.分表 if 数值.分表 is not None else (分,)
        秒表=数值.秒表 if 数值.秒表 is not None else (秒,)
        已有日期=(
            周几 is not None or 数值.月日表 is not None
            or 数值.年日表 is not None or 数值.周号表 is not None
        )
        if 已有日期:
            return 替换(数值,时表=时表,分表=分表,秒表=秒表),周几
        if 频率=='WEEKLY':
            周几=((None,瞬间工具.周一始星期(年,月,日)),)
        月日表=数值.月日表
        if 频率 in ('MONTHLY','YEARLY'):
            月日表=(日,)
        月表=数值.月表
        if 频率=='YEARLY' and 数值.月表 is None:
            月表=(月,)
        return 替换(
            数值,时表=时表,分表=分表,秒表=秒表,月日表=月日表,月表=月表,
        ),周几

    @staticmethod
    def 升序时间(值表:tuple|None)->tuple:
        '时间列表按升序保存，一天里的发生就按时间先后出现'
        if 值表 is None:
            return ()
        return tuple(sorted(值表))

    @staticmethod
    def 准备重复规则(文本:object,拒绝无效集合位置:bool)->重复准备:
        '完整校验后得到枚举输入。存下来的表达式不含默认部件'
        起始行,规则行=重复规则解析工具.重复行(文本)
        时区,起始墙=重复规则解析工具.解析起点(起始行)
        起点字段=瞬间工具.纪元毫秒转公历(起始墙)
        if 瞬间工具.解析本地瞬间(本地日历时刻(*起点字段),时区) is None:
            raise 规则语法错误('DTSTART 必须是该时区里真实存在的本地时间')
        部件=重复规则解析工具.规则部件(规则行)
        频率=重复规则解析工具.读频率(部件.get('FREQ'))
        间隔=重复规则解析工具.读正整数(
            部件.get('INTERVAL'),None,'INTERVAL 必须是正整数',
        )
        if 间隔 is None:
            间隔=1
        次数=重复规则解析工具.读正整数(
            部件.get('COUNT'),最大次数,
            f'COUNT 必须是 1 到 {最大次数} 的整数，更长的有限重复请用 UNTIL',
        )
        直到=重复规则解析工具.读直到(部件.get('UNTIL'))
        周始=重复规则解析工具.读周始(部件.get('WKST'))
        数值=规则数值.从部件(部件)
        周几,序数个数=重复规则解析工具.解析周几(部件.get('BYDAY'))
        重复规则解析工具.校验组合(频率,数值,周几,序数个数,次数,直到)
        合并,周几=重复规则解析工具.套用默认(频率,数值,周几,起始墙)
        重复规则解析工具.校验代价(频率,合并,周几,拒绝无效集合位置)
        上限=四位年上界毫秒 if 直到 is None else 直到
        无效上限=圈毫秒*间隔//重复规则解析工具.最大公约数(
            间隔,周期个数[频率],
        )
        return 重复准备(
            起始行+'\n'+规则行,时区,起始墙,频率,间隔,周始,次数,上限,
            重复规则解析工具.升序时间(合并.时表),
            重复规则解析工具.升序时间(合并.分表),
            重复规则解析工具.升序时间(合并.秒表),
            合并.月表,合并.月日表,合并.年日表,
            合并.周号表,周几,合并.位置表,无效上限,末墙,
        )
