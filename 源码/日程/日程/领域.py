'''主机日程的提醒记录、七种时机、周期发生、本地日历和提醒文本'''
from __future__ import annotations
lazy import re
lazy from json import dumps as 编码
lazy from uuid import uuid4 as 新编号
lazy from dataclasses import dataclass as 数据类,replace as 替换
lazy from datetime import datetime as 日期时间,timezone as 时区类,timedelta as 时间差,date as 日期类
lazy from zoneinfo import ZoneInfo as 区时
lazy from ...基础设施.通用工具 import 重载运算符
lazy from ...工具.值 import 解析数据类,字段,字段要求工具
lazy from ...工具.时间 import (
    到期发生,
    四位年下界毫秒,
    四位年上界毫秒,
    本地日历时刻,
    瞬间工具,
    时区工具,
    定时规则,
    重复规则,
    时间规则错误,
    瞬间格式错误,
    时区非法错误,
    发生计算错误,
)
lazy from .异常 import 日程日志错误,日程输入错误,日程规则非法

最短固定间隔秒=60
标题上限=120
默认列出上限=100
最大列出上限=500
一天毫秒=86400000
_时钟=re.compile(r'^(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\.[0-9]{1,3})?\Z')
_存储瞬间=re.compile(
    r'^(\d{4})-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])'
    r'T([01][0-9]|2[0-3]):([0-5][0-9]):([0-5][0-9])\.([0-9]{3})'
    r'(Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])\Z',
    re.ASCII,
)
_纪元日序=日期类(1970,1,1).toordinal()
_最大日序=日期类.max.toordinal()
_搜索末日序=_最大日序+1#10000-01-01，只有正偏移时区的本地日期会落到这一天
_瞬间日志消息='scheduledAt 必须是规范的四位年份 RFC 3339 UTC 瞬间。'


@数据类(frozen=True)
class 延迟时机:
    '创建后经过固定秒数触发一次'
    种类='after'
    延迟秒:int


@数据类(frozen=True)
class 绝对时机:
    '只在预定时刻触发一次，时刻写在记录的预定时刻上；输入阶段携带时刻规格'
    种类='at'
    时刻:object=None


@数据类(frozen=True)
class 间隔时机:
    '每隔固定秒数再次触发'
    种类='every'
    间隔秒:int


@数据类(frozen=True)
class 每日时机:
    '每天在给定时区的本地钟面时刻触发'
    种类='daily'
    时刻:str
    时区:str


@数据类(frozen=True)
class 每周时机:
    '每周在给定时区的选定星期和钟面时刻触发'
    种类='weekly'
    时刻:str
    时区:str
    星期:tuple


@数据类(frozen=True)
class 定时时机:
    '按五段 cron 表达式在给定时区触发'
    种类='cron'
    表达式:str
    时区:str


@数据类(frozen=True)
class 重复时机:
    '按 RFC 5545 子集重复规则触发。时区由规则里的 DTSTART 决定'
    种类='rrule'
    规则:str


class 日程瞬间校验工具:
    '已存 scheduledAt 的规范瞬间校验'

    @staticmethod
    def 校验瞬间值(值:object)->object:
        '已存 scheduledAt 必须原样就是规范四位年瞬间；校验失败转成 ValueError 供字段声明包装'
        try:
            瞬间工具.解析四位年瞬间(值)
        except 瞬间格式错误 as 错误:
            raise ValueError(_瞬间日志消息) from 错误
        return 值

class 日程编码工具:
    '模型可见文本里的 JSON 转义：非 ASCII 原样保留，分隔符不留空格'
    @staticmethod
    def 紧凑json(值:object)->str:
        '把值写成紧凑 JSON 文本，正文里的引号与换行不会打断固定行'
        return 编码(值,ensure_ascii=False,separators=(',',':'),allow_nan=False)


@解析数据类(错误=日程日志错误)
class 提醒记录:
    '一条提醒的身份、文本、时机与下一次已提交的 UTC 时刻；各 kind 由下面七个变体承载'
    标识:str=字段(键名='id',最小长度=1,首尾无空白=True)
    标题:str=字段(键名='title',最小长度=1,最大长度=标题上限,首尾无空白=True)
    正文:str=字段(键名='prompt',最小长度=1,首尾无空白=True)
    预定时刻:str=字段(键名='scheduledAt',校验=日程瞬间校验工具.校验瞬间值)

    @重载运算符('|')
    def 补(自身,补丁:dict)->提醒记录:
        '按字段名生成新记录，原记录不变'
        return 替换(自身,**补丁)

    @property
    def 时机(自身)->延迟时机|绝对时机|间隔时机|每日时机|每周时机|定时时机|重复时机:
        '把记录的时机字段还原成时机对象，供比较和重建复用'
        if isinstance(自身,延迟提醒):
            return 延迟时机(自身.延迟秒)
        if isinstance(自身,绝对提醒):
            return 绝对时机()
        if isinstance(自身,间隔提醒):
            return 间隔时机(自身.间隔秒)
        if isinstance(自身,每日提醒):
            return 每日时机(自身.时刻,自身.时区名)
        if isinstance(自身,每周提醒):
            return 每周时机(自身.时刻,自身.时区名,自身.星期)
        if isinstance(自身,定时提醒):
            return 定时时机(自身.表达式,自身.时区名)
        return 重复时机(自身.规则)

    def 是否循环(自身)->bool:
        'every、daily、weekly、cron、rrule 还会再次发生'
        return isinstance(自身,(间隔提醒,每日提醒,每周提醒,定时提醒,重复提醒))

    def 本地时间(自身,瞬间文本:str)->str:
        '按本记录的规则时区写出带数字偏移的本地 ISO 瞬间'
        return 墙钟工具.格式化瞬间(自身.时区(),瞬间文本)

    def 时区(自身)->str:
        '规则时区。rrule 的时区写在规则文本里，其余没有时区字段的种类按 UTC'
        if isinstance(自身,重复提醒):
            try:
                return 重复规则.解析(自身.规则).时区
            except 时间规则错误 as 错误:
                raise 日程日志错误('已存重复规则无法解析。') from 错误
        if isinstance(自身,(每日提醒,每周提醒,定时提醒)):
            return 自身.时区名
        return 'UTC'

    def 周期发生(自身,接受毫秒:int)->到期发生:
        '按时机取最近一次已到期，以及其后的下一次'
        if isinstance(自身,间隔提醒):
            目标=自身.预定毫秒(自身.预定时刻)
            间隔=自身.间隔秒*1000
            接受=自身.校验决策('every',接受毫秒)
            if 接受<目标:
                raise 日程日志错误('every 派发不能早于当前的 scheduledAt。')
            出现=目标+((接受-目标)//间隔)*间隔
            这次=自身.发生时刻文本(出现)
            下次=出现+间隔
            if not 瞬间工具.是否四位年瞬间(下次):
                return 到期发生(这次)
            return 到期发生(这次,自身.发生时刻文本(下次))
        if isinstance(自身,每日提醒):
            决策=自身.校验决策('daily',接受毫秒)
            已存=自身.预定毫秒(自身.预定时刻)
            if 决策<已存:
                raise 日程日志错误('daily 派发不能早于当前的 scheduledAt。')
            出现=墙钟工具.最近到期(自身.时区名,None,自身.时刻,决策,已存)
            出现文本=自身.发生时刻文本(出现)
            下次=墙钟工具.下一次(自身.时刻,自身.时区名,决策,None,出现)
            if 下次 is None:
                return 到期发生(出现文本)
            return 到期发生(出现文本,下次)
        if isinstance(自身,每周提醒):
            决策=自身.校验决策('weekly',接受毫秒)
            已存=自身.预定毫秒(自身.预定时刻)
            if 决策<已存:
                raise 日程日志错误('weekly 派发不能早于当前的 scheduledAt。')
            星期集合=set(自身.星期)
            出现=墙钟工具.最近到期(自身.时区名,星期集合,自身.时刻,决策,已存)
            出现文本=自身.发生时刻文本(出现)
            下次=墙钟工具.下一次(自身.时刻,自身.时区名,决策,星期集合,出现)
            if 下次 is None:
                return 到期发生(出现文本)
            return 到期发生(出现文本,下次)
        if isinstance(自身,定时提醒):
            决策=自身.校验决策('cron',接受毫秒)
            if 决策<自身.预定毫秒(自身.预定时刻):
                raise 日程日志错误('cron 派发不能早于当前的 scheduledAt。')
            try:
                规则=定时规则.解析(自身.表达式,自身.时区名)
            except 时间规则错误 as 错误:
                raise 日程日志错误('已存 cron 无法解析。') from 错误
            try:
                return 规则.解析发生(自身.预定时刻,决策)
            except 发生计算错误 as 错误:
                raise 日程日志错误('cron 发生无法计算。') from 错误
        if isinstance(自身,重复提醒):
            决策=自身.校验决策('rrule',接受毫秒)
            if 决策<自身.预定毫秒(自身.预定时刻):
                raise 日程日志错误('rrule 派发不能早于当前的 scheduledAt。')
            try:
                规则=重复规则.解析(自身.规则)
            except 时间规则错误 as 错误:
                raise 日程日志错误('已存 rrule 无法解析。') from 错误
            try:
                return 规则.解析发生(自身.预定时刻,决策)
            except 发生计算错误 as 错误:
                raise 日程日志错误('rrule 发生无法计算。') from 错误
        raise 日程日志错误('只有循环日程才有下一次发生。')

    def 提醒文本(自身,发生时刻:str)->str:
        '一条到期提醒。编号和正文用 JSON 转义，避免正文打断固定行'
        return '\n'.join([
            '[SCHEDULE REMINDER]',
            '这是来自用户的定时消息',
            'schedule_id_json: '+日程编码工具.紧凑json(自身.标识),
            'occurrence_at: '+发生时刻,
            'reminder_prompt_json: '+日程编码工具.紧凑json(自身.正文),
        ])

    @classmethod
    def 解析(类,载荷:object)->提醒记录:
        '按 kind 把已存字典解析成对应种类变体；拒绝非对象、未知种类与非法字段'
        return 字段要求工具.解析联合(延迟提醒|绝对提醒|间隔提醒|每日提醒|每周提醒|定时提醒|重复提醒,载荷,日程日志错误,'日程记录')

    @staticmethod
    def 校验标题(值:object)->str:
        '已存标题必须本来就裁过，并且不超过上限'
        if not isinstance(值,str) or len(值.strip())==0:
            raise 日程日志错误('标题必填，裁剪后不能为空。')
        if len(值)>标题上限:
            raise 日程日志错误(f'标题至多 {标题上限} 个字符。')
        if 值.strip()!=值:
            raise 日程日志错误('标题必须已裁剪。')
        return 值

    @staticmethod
    def 校验标识(值:object)->str:
        '标识非空，且两端不能有空白'
        if not isinstance(值,str) or len(值)==0 or 值.strip()!=值:
            raise 日程日志错误('日程 id 必须是非空字符串，且两端不能有空白。')
        return 值

    @staticmethod
    def 校验瞬间(值:object)->str:
        '已存 scheduledAt 必须原样就是规范四位年瞬间'
        if not isinstance(值,str):
            raise 日程日志错误(_瞬间日志消息)
        try:
            瞬间工具.解析四位年瞬间(值)
        except 瞬间格式错误 as 错误:
            raise 日程日志错误(_瞬间日志消息) from 错误
        return 值

    @staticmethod
    def 预定毫秒(文本:object)->int:
        '已存预定时刻换毫秒。解析失败说明记录已坏'
        try:
            return 瞬间工具.解析四位年瞬间(文本)
        except 瞬间格式错误 as 错误:
            raise 日程日志错误(_瞬间日志消息) from 错误

    @staticmethod
    def 发生时刻文本(毫秒:int)->str:
        '发生时刻必须能写回规范瞬间'
        文本=瞬间工具.格式化四位年瞬间(毫秒)
        if not isinstance(文本,str):
            raise 日程日志错误('发生时刻无法格式化成四位年份瞬间。')
        return 文本

    @staticmethod
    def 校验决策(种类:str,接受毫秒:object)->object:
        '决策时刻本身必须落在四位年里'
        if not 瞬间工具.是否四位年瞬间(接受毫秒):
            raise 日程日志错误(f'{种类} 的 acceptedAt 必须是可表示的四位年份瞬间。')
        return 接受毫秒

    @classmethod
    def 构造提醒消息(类,文本:str)->dict:
        '一条带来源 schedule 的用户消息。编号用 uuid4'
        return {
            'id':str(新编号()),
            'role':'user',
            'content':[{'type':'text','text':文本}],
            'source':{'kind':'schedule'},
        }


@解析数据类(错误=日程日志错误)
class 延迟提醒(提醒记录):
    '创建后经过固定秒数触发一次的提醒记录'
    延迟秒:int=字段(键名='afterSeconds',最小值=1)
    种类:str=字段(键名='kind',固定为='after')


@解析数据类(错误=日程日志错误)
class 绝对提醒(提醒记录):
    '只在预定时刻触发一次的提醒记录，时刻写在预定时刻上'
    种类:str=字段(键名='kind',固定为='at')


@解析数据类(错误=日程日志错误)
class 间隔提醒(提醒记录):
    '每隔固定秒数再次触发的提醒记录'
    间隔秒:int=字段(键名='everySeconds',最小值=最短固定间隔秒)
    种类:str=字段(键名='kind',固定为='every')


@解析数据类(错误=日程日志错误)
class 每日提醒(提醒记录):
    '每天在给定时区的本地钟面时刻触发的提醒记录'
    时刻:str=字段(键名='time')
    时区名:str=字段(键名='timeZone')
    种类:str=字段(键名='kind',固定为='daily')

    def __post_init__(自身):
        '已存时刻和时区必须已经是规范形'
        时机字段工具.已规范时刻(自身.时刻,'daily')
        时机字段工具.已规范时区名(自身.时区名,'daily')


@解析数据类(错误=日程日志错误)
class 每周提醒(提醒记录):
    '每周在给定时区的选定星期和钟面时刻触发的提醒记录'
    时刻:str=字段(键名='time')
    时区名:str=字段(键名='timeZone')
    星期:tuple[int,...]=字段(键名='weekdays',元素最小值=1,元素最大值=7)
    种类:str=字段(键名='kind',固定为='weekly')

    def __post_init__(自身):
        '已存时区、时刻与星期必须已规范化'
        时机字段工具.已规范时区名(自身.时区名,'weekly')
        时机字段工具.已规范时刻(自身.时刻,'weekly')
        原始=list(自身.星期)
        try:
            规范=时机字段工具.规范星期(原始)
        except 日程输入错误 as 错误:
            raise 日程日志错误(str(错误)) from 错误
        if 原始!=规范:
            raise 日程日志错误('weekly 的 weekdays 必须已规范化为不重复的升序 ISO 星期。')


@解析数据类(错误=日程日志错误)
class 定时提醒(提醒记录):
    '按五段 cron 表达式在给定时区触发的提醒记录'
    表达式:str=字段(键名='expression')
    时区名:str=字段(键名='timeZone')
    种类:str=字段(键名='kind',固定为='cron')

    def __post_init__(自身):
        '已存 cron 时区与表达式必须已规范化'
        时机字段工具.已规范时区名(自身.时区名,'cron')
        try:
            规范=定时规则.解析(自身.表达式,'UTC').表达式
        except 时间规则错误 as 错误:
            raise 日程日志错误('已存 cron 表达式无法规范化。') from 错误
        if 自身.表达式!=规范:
            raise 日程日志错误('cron 表达式必须已规范化。')


@解析数据类(错误=日程日志错误)
class 重复提醒(提醒记录):
    '按 RFC 5545 子集重复规则触发的提醒记录。时区由规则里的 DTSTART 决定'
    规则:str=字段(键名='rrule')
    种类:str=字段(键名='kind',固定为='rrule')

    def __post_init__(自身):
        '已存 rrule 必须已规范化且能解析'
        try:
            规范=重复规则.解析(自身.规则).表达式
        except 时间规则错误 as 错误:
            raise 日程日志错误('已存 rrule 无法规范化：'+str(错误)) from 错误
        if 自身.规则!=规范:
            raise 日程日志错误('rrule 必须已规范化。')


@数据类(frozen=True)
class 批量提醒项:
    '固定频率批次里的一条：记录，以及这次该响的时刻'
    记录:提醒记录
    发生时刻:str

    @staticmethod
    def 拼成文本(条目列表:list)->str:
        '一批循环提醒合成一条。顺序跟传入的批次一致'
        载荷=[]
        for 条目 in 条目列表:
            载荷.append({
                'schedule_id':条目.记录.标识,
                'occurrence_at':条目.发生时刻,
                'reminder_prompt':条目.记录.正文,
            })
        return '\n'.join([
            '[SCHEDULE REMINDER BATCH]',
            '这是来自用户的定时消息',
            'reminders_json: '+日程编码工具.紧凑json(载荷),
        ])


class 墙钟工具:
    '按规则时区在本地日历上找发生时刻，并把 UTC 瞬间写成带数字偏移的本地文本'
    @staticmethod
    def 时区(时区名:str)->object:
        'UTC 用固定偏移，其余交给 zoneinfo。加载失败说明已存时区已坏'
        if 时区名=='UTC':
            return 时区类.utc
        try:
            return 区时(时区名)
        except (KeyError,ValueError,OSError) as 错误:
            raise 日程日志错误('规则时区无法加载。') from 错误

    @staticmethod
    def 本地日期序(毫秒:int,时区名:str)->int:
        'UTC 毫秒在该时区的本地公历日序。探针夹在四位年边界内取偏移，避开 datetime 年界溢出'
        时区对象=墙钟工具.时区(时区名)
        探针=毫秒
        if 探针<四位年下界毫秒+2*一天毫秒:
            探针=四位年下界毫秒+2*一天毫秒
        elif 探针>四位年上界毫秒-2*一天毫秒:
            探针=四位年上界毫秒-2*一天毫秒
        世界=日期时间(1970,1,1,tzinfo=时区类.utc)+时间差(milliseconds=探针)
        偏移=世界.astimezone(时区对象).utcoffset()
        if 偏移 is None:
            raise 日程日志错误('时区偏移无法计算。')
        本地毫秒=毫秒+偏移//时间差(milliseconds=1)
        日序=本地毫秒//一天毫秒+_纪元日序
        if 日序<1 or 日序>_搜索末日序:
            raise 日程日志错误('本地日期超出可搜索范围。')
        return 日序

    @staticmethod
    def 本地瞬间(日序:int,时间文本:object,时区名:str)->int|None:
        '本地日序和 HH:mm:ss.SSS 换成纪元毫秒。夏令时缺口返回 None'
        if (not isinstance(时间文本,str) or len(时间文本)!=12 or 时间文本[2]!=':'
                or 时间文本[5]!=':' or 时间文本[8]!='.'):
            raise 日程日志错误('本地时间必须是 HH:mm:ss.SSS。')
        时=int(时间文本[0:2])
        分=int(时间文本[3:5])
        秒=int(时间文本[6:8])
        毫秒=int(时间文本[9:12])
        if 日序<1:
            raise 日程日志错误('本地日期超出可搜索范围。')
        if 日序<=_最大日序:
            那天=日期类.fromordinal(日序)
            年,月,日号=那天.year,那天.month,那天.day
        elif 日序==_搜索末日序:
            年,月,日号=10000,1,1
        else:
            raise 日程日志错误('本地日期超出可搜索范围。')
        时刻=本地日历时刻(年,月,日号,时,分,秒,毫秒)
        return 瞬间工具.解析本地瞬间(时刻,时区名)

    @staticmethod
    def 下一次(时间文本:str,时区名:str,现在:int,星期集合:set|None,已发生毫秒:int|None)->str|None:
        '严格晚于现在，并且晚于已发生那次的本地日。缺口跳过，超出上界就停'
        if not 瞬间工具.是否四位年瞬间(现在):
            return None
        序=墙钟工具.本地日期序(现在,时区名)
        if 已发生毫秒 is not None:
            起序=墙钟工具.本地日期序(已发生毫秒,时区名)
            if 序<=起序:
                序=起序+1
        while 序<=_搜索末日序:
            if 星期集合 is None or (序-1)%7+1 in 星期集合:
                候选=墙钟工具.本地瞬间(序,时间文本,时区名)
                if 候选 is not None and 候选>现在:
                    if not 瞬间工具.是否四位年瞬间(候选):
                        return None
                    文本=瞬间工具.格式化四位年瞬间(候选)
                    if not isinstance(文本,str):
                        return None
                    return 文本
            序=序+1
        return None

    @staticmethod
    def 最近到期(时区名:str,星期集合:set|None,时间文本:str,接受毫秒:int,已存目标:int)->int:
        '从决策的 UTC 日期再加一天往回找。偏移不到 24 小时，多看一天才盖得住'
        序=墙钟工具.本地日期序(接受毫秒,'UTC')+1
        while 序>=1:
            if 星期集合 is None or (序-1)%7+1 in 星期集合:
                候选=墙钟工具.本地瞬间(序,时间文本,时区名)
                if 候选 is not None and 候选<=接受毫秒:
                    if 候选>=已存目标:
                        return 候选
                    return 已存目标
            if 序<=1:
                break
            序=序-1
        raise 日程日志错误('找不到不晚于决策时刻的本地发生。')

    @staticmethod
    def 格式化瞬间(时区名:str,瞬间文本:str)->str:
        '输出秒精度本地 ISO，偏移用数字，例如 2099-01-01T09:00:00+08:00'
        try:
            毫秒=瞬间工具.解析四位年瞬间(瞬间文本)
        except 瞬间格式错误 as 错误:
            raise 日程日志错误('瞬间不是规范的四位年份 UTC 时间。') from 错误
        时区对象=墙钟工具.时区(时区名)
        世界=日期时间(1970,1,1,tzinfo=时区类.utc)+时间差(milliseconds=毫秒)
        try:
            本地=世界.astimezone(时区对象)
        except (OverflowError,OSError,ValueError) as 错误:
            raise 日程日志错误('瞬间无法换算到规则时区。') from 错误
        偏移=本地.utcoffset()
        if 偏移 is None:
            raise 日程日志错误('规则时区没有数字偏移。')
        总秒=int(偏移.total_seconds())
        if 总秒<0:
            符号='-'
            总秒=-总秒
        else:
            符号='+'
        小时,余数=divmod(总秒,3600)
        分钟,秒数=divmod(余数,60)
        if 秒数==0:
            偏移文本=f'{符号}{小时:02d}:{分钟:02d}'
        else:
            偏移文本=f'{符号}{小时:02d}:{分钟:02d}:{秒数:02d}'
        return 本地.strftime('%Y-%m-%dT%H:%M:%S')+偏移文本

    @staticmethod
    def 格式化本地时间(记录:dict,瞬间文本:str)->str:
        '按目录项字典的规则时区格式化瞬间。这是跨包边界的 dict 入口，按存储键读一次'
        if 记录['kind']=='rrule':
            try:
                时区名=重复规则.解析(记录['rrule']).时区
            except 时间规则错误 as 错误:
                raise 日程日志错误('已存重复规则无法解析。') from 错误
        elif 'timeZone' not in 记录 or 记录['timeZone'] is None:
            时区名='UTC'
        else:
            时区名=记录['timeZone']
        return 墙钟工具.格式化瞬间(时区名,瞬间文本)


class 时机字段工具:
    '时机字段的规范化：钟面时刻、星期集合，以及已存值是否已经是规范形'
    @staticmethod
    def 规范时刻(文本:object,选择器:str)->str:
        '收成 HH:mm:ss.SSS。闰秒和 24:00 都不收'
        匹配=None if not isinstance(文本,str) else _时钟.fullmatch(文本)
        if 匹配 is None:
            raise 日程规则非法(
                f'{选择器}.time 必须使用 HH:mm:ss，可选 1 到 3 位小数，不能是闰秒或 24:00。',
            )
        小数=匹配.group(1)
        if 小数 is None:
            小数='000'
        else:
            小数=小数.ljust(3,'0')
        return 文本[:8]+'.'+小数

    @staticmethod
    def 规范星期(星期:object)->list:
        '收成不重复的升序 ISO 星期，周一是 1，周日是 7'
        if not isinstance(星期,list) or len(星期)==0:
            raise 日程规则非法('weekly.weekdays 必须是非空的 ISO 星期数组。')
        见到=set()
        for 日号 in 星期:
            if isinstance(日号,bool) or not isinstance(日号,int) or 日号<1 or 日号>7:
                raise 日程规则非法('weekly.weekdays 的每一项必须是 1（周一）到 7（周日）的整数。')
            if 日号 in 见到:
                raise 日程规则非法(f'weekly.weekdays 不能重复星期 {日号}。')
            见到.add(日号)
        return sorted(见到)

    @staticmethod
    def 已规范时刻(文本:object,种类:str)->str:
        '已存时刻必须已经是三位小数，不能靠这次读取再补零'
        if not isinstance(文本,str):
            raise 日程日志错误(f'{种类} 的 time 必须是字符串。')
        try:
            规范=时机字段工具.规范时刻(文本,种类)
        except 日程输入错误 as 错误:
            raise 日程日志错误(str(错误)) from 错误
        if 文本!=规范:
            raise 日程日志错误(f'{种类} 的 time 必须已规范化为 HH:mm:ss.SSS。')
        return 文本

    @staticmethod
    def 已规范时区名(文本:object,种类:str)->str:
        '已存时区名必须和规范化结果逐字相同'
        if not isinstance(文本,str):
            raise 日程日志错误(f'{种类} 的 timeZone 必须是字符串。')
        try:
            规范名=时区工具.规范化时区(文本)
        except 时区非法错误 as 错误:
            raise 日程日志错误(f'{种类} 的 timeZone 无法规范化。') from 错误
        if 文本!=规范名:
            raise 日程日志错误(f'{种类} 的 timeZone 必须已是规范时区名。')
        return 文本


class 存储字段工具:
    '存储行字段的形状检查。时刻、会话标识、任务键这些在提醒记录与任务行上共用'
    @staticmethod
    def 要求瞬间(文本:object,字段名:str)->str:
        '存储瞬间必须是三位小数的四位年份 ISO 文本，月日真实存在'
        if not isinstance(文本,str) or 文本.startswith('0000-'):
            raise 日程日志错误(f'{字段名} 必须是三位小数的四位年份 ISO 瞬间。')
        匹配=_存储瞬间.fullmatch(文本)
        if 匹配 is None:
            raise 日程日志错误(f'{字段名} 必须是三位小数的四位年份 ISO 瞬间。')
        try:
            日期时间(
                int(匹配.group(1)),int(匹配.group(2)),int(匹配.group(3)),
                int(匹配.group(4)),int(匹配.group(5)),int(匹配.group(6)),
            )
        except ValueError:
            raise 日程日志错误(f'{字段名} 必须是三位小数的四位年份 ISO 瞬间。') from None
        return 文本

    @staticmethod
    def 要求会话标识(值:object,说明:str)->str:
        '会话标识只要求非空字符串，不裁剪'
        if not isinstance(值,str) or len(值)==0:
            raise 日程日志错误(说明)
        return 值


class 载荷校验工具:
    '已存载荷与工具输入共用的形状检查：只认对象，键集必须恰好对上'
    @staticmethod
    def 是对象(值:object)->bool:
        '只认 dict。列表不能当记录'
        return isinstance(值,dict)

    @staticmethod
    def 恰好含键(载荷:dict,期望键:tuple|list)->bool:
        '期望的键都在，且没有多余的键'
        if len(载荷)!=len(期望键):
            return False
        for 字段名 in 期望键:
            if 字段名 not in 载荷:
                return False
        return True

