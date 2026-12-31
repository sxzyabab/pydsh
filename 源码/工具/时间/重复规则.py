'''重复规则的周期枚举、下次和解析发生。语法校验在重复规则解析.py。

BYSETPOS 先丢掉周期锚点之前的墙钟，再按位置选取，和 dateutil 的第一周期截断一致。
'''
from __future__ import annotations
lazy from ..值 import 解析元类
lazy from .异常 import 发生计算错误
lazy from .周期 import 到期发生,到期决策工具
lazy from .瞬间 import (
    四位年下界毫秒,
    四位年上界毫秒,
    瞬间工具,
    时区工具,
    本地日历时刻,
    日毫秒,
)
lazy from .重复规则解析 import 重复规则解析工具,重复准备


class 发生窗:
    '决策时刻之前的最近一次，以及其后的下一次'
    def __init__(自身):
        '两次都可以还没找到'
        自身.最近=None
        自身.下次=None


class 重复日期工具:
    'BY 日期条件：月日、年日、周号、星期选择与它们的组合'
    @staticmethod
    def 月日命中(年:int,月:int,日:int,表:tuple)->bool:
        '正数是月内第几天，负数从月末倒着数'
        if 日 in 表:
            return True
        return 日-瞬间工具.月长(年,月)-1 in 表

    @staticmethod
    def 年日命中(年:int,月:int,日:int,表:tuple)->bool:
        '正数从 1 月 1 日起，负数从年末倒着数'
        序=瞬间工具.公历到日序(年,月,日)-瞬间工具.公历到日序(年,1,1)+1
        if 序 in 表:
            return True
        长=366 if 瞬间工具.是闰年(年) else 365
        return 序-长-1 in 表

    @staticmethod
    def 所在周起(日期:tuple,周始:int)->tuple:
        '不晚于这一天、且星期等于周始的那一天'
        偏移=(瞬间工具.周一始星期(日期[0],日期[1],日期[2])-周始)%7
        return 瞬间工具.加公历日(日期,-偏移)

    @staticmethod
    def 年周一起(年:int,周始:int)->tuple:
        '含有 1 月 4 日的那一周。这一周在该年至少有四天'
        return 重复日期工具.所在周起((年,1,4),周始)

    @staticmethod
    def 年末周数(年:int,周始:int)->int:
        '12 月 28 日所在的周是该年最后一周'
        首=重复日期工具.年周一起(年,周始)
        末=重复日期工具.所在周起((年,12,28),周始)
        return (
            瞬间工具.公历到日序(末[0],末[1],末[2])
            -瞬间工具.公历到日序(首[0],首[1],首[2])
        )//7+1

    @staticmethod
    def 展开周号(年:int,周号:int,周始:int)->list:
        '一个周号的七天。周号可以落在上一年或下一年'
        总数=重复日期工具.年末周数(年,周始)
        实际=周号
        if 实际<0:
            实际=总数+实际+1
        if 实际<1 or 实际>总数:
            return []
        起点=瞬间工具.加公历日(重复日期工具.年周一起(年,周始),(实际-1)*7)
        结果=[]
        序号=0
        while 序号<7:
            结果.append(瞬间工具.加公历日(起点,序号))
            序号+=1
        return 结果

    @staticmethod
    def 月内序数日(年:int,月:int,序数:int,周几:int)->int|None:
        '这个月的第几个星期几。不存在时返回 None'
        if 序数>0:
            差=(周几-瞬间工具.周一始星期(年,月,1))%7
            日=1+差+(序数-1)*7
        else:
            长=瞬间工具.月长(年,月)
            差=(瞬间工具.周一始星期(年,月,长)-周几)%7
            日=长-差+(序数+1)*7
        if 日<1 or 日>瞬间工具.月长(年,月):
            return None
        return 日

    @staticmethod
    def 年内序数日(年:int,序数:int,周几:int)->tuple|None:
        '这一年的第几个星期几。不存在时返回 None'
        if 序数>0:
            差=(周几-瞬间工具.周一始星期(年,1,1))%7
            序=瞬间工具.公历到日序(年,1,1)+差+(序数-1)*7
            if 序>瞬间工具.公历到日序(年,12,31):
                return None
            return 瞬间工具.日序转公历(序)
        差=(瞬间工具.周一始星期(年,12,31)-周几)%7
        序=瞬间工具.公历到日序(年,12,31)-差+(序数+1)*7
        if 序<瞬间工具.公历到日序(年,1,1):
            return None
        return 瞬间工具.日序转公历(序)

    @staticmethod
    def 周几命中(准备:重复准备,日期:tuple,周期年:int)->bool:
        '任一 BYDAY 项命中即可。有 BYMONTH 时，序数算在月内而不是年内'
        年,月,日=日期
        周=瞬间工具.周一始星期(年,月,日)
        for 序数,周几 in 准备.周几表:
            if 周!=周几:
                continue
            if 序数 is None:
                return True
            if 准备.频率=='MONTHLY' or 准备.月表 is not None:
                if 重复日期工具.月内序数日(年,月,序数,周几)==日:
                    return True
            elif 重复日期工具.年内序数日(周期年,序数,周几)==日期:
                return True
        return False

    @staticmethod
    def 日期命中(准备:重复准备,日期:tuple,周期年:int)->bool:
        '全部已给出的 BY 日期条件都要满足'
        年,月,日=日期
        if 准备.月表 is not None and 月 not in 准备.月表:
            return False
        if 准备.月日表 is not None and not 重复日期工具.月日命中(
                年,月,日,准备.月日表):
            return False
        if 准备.年日表 is not None and not 重复日期工具.年日命中(
                年,月,日,准备.年日表):
            return False
        if 准备.周号表 is not None:
            命中周=False
            for 周号 in 准备.周号表:
                for 候选 in 重复日期工具.展开周号(周期年,周号,准备.周始):
                    if 候选==日期:
                        命中周=True
                        break
                if 命中周:
                    break
            if not 命中周:
                return False
        if 准备.周几表 is not None and not 重复日期工具.周几命中(
                准备,日期,周期年):
            return False
        return True

    @staticmethod
    def 筛日期(准备:重复准备,候选:list,周期年:int)->list:
        '去掉不命中的日期，并按时间排序'
        见过=set()
        命中=[]
        for 日期 in 候选:
            if 日期 in 见过:
                continue
            见过.add(日期)
            if 重复日期工具.日期命中(准备,日期,周期年):
                命中.append(日期)
        命中.sort()
        return 命中

    @staticmethod
    def 年周期日期(准备:重复准备,年:int)->list:
        '一年里可能发生的日期。周号可以带上相邻年的几天'
        if 准备.周号表 is not None:
            候选=[]
            for 周号 in 准备.周号表:
                for 日期 in 重复日期工具.展开周号(年,周号,准备.周始):
                    候选.append(日期)
            return 重复日期工具.筛日期(准备,候选,年)
        if 准备.年日表 is not None:
            长=366 if 瞬间工具.是闰年(年) else 365
            起点=瞬间工具.公历到日序(年,1,1)
            候选=[]
            for 年日 in 准备.年日表:
                序=年日
                if 序<0:
                    序=长+序+1
                if 1<=序<=长:
                    候选.append(瞬间工具.日序转公历(起点+序-1))
            return 重复日期工具.筛日期(准备,候选,年)
        if 准备.月表 is not None:
            候选=[]
            for 月 in sorted(准备.月表):
                日=1
                长=瞬间工具.月长(年,月)
                while 日<=长:
                    候选.append((年,月,日))
                    日+=1
            return 重复日期工具.筛日期(准备,候选,年)
        候选=[]
        序=瞬间工具.公历到日序(年,1,1)
        长=366 if 瞬间工具.是闰年(年) else 365
        序号=0
        while 序号<长:
            候选.append(瞬间工具.日序转公历(序+序号))
            序号+=1
        return 重复日期工具.筛日期(准备,候选,年)

    @staticmethod
    def 月周期日期(准备:重复准备,年:int,月:int)->list:
        '这个月里命中的日期'
        if 准备.月表 is not None and 月 not in 准备.月表:
            return []
        候选=[]
        日=1
        长=瞬间工具.月长(年,月)
        while 日<=长:
            候选.append((年,月,日))
            日+=1
        return 重复日期工具.筛日期(准备,候选,年)

    @staticmethod
    def 周周期日期(准备:重复准备,周起:tuple)->list:
        '从周始起的七天'
        候选=[]
        序号=0
        while 序号<7:
            候选.append(瞬间工具.加公历日(周起,序号))
            序号+=1
        return 重复日期工具.筛日期(准备,候选,周起[0])

    @staticmethod
    def 日周期日期(准备:重复准备,日期:tuple)->list:
        '这一天本身。不命中时为空'
        if 重复日期工具.日期命中(准备,日期,日期[0]):
            return [日期]
        return []


class 重复枚举工具:
    '把日历周期展开成墙钟毫秒，并处理 BYSETPOS 与周期对齐'
    @staticmethod
    def 选取位置(墙们:list,位置表:tuple)->list:
        '1 从前往后，负数从后往前。同一个发生被两个位置同时选中时只留一次'
        总数=len(墙们)
        索引=set()
        for 位置 in 位置表:
            if 位置>0:
                下标=位置-1
            else:
                下标=总数+位置
            if 0<=下标<总数:
                索引.add(下标)
        结果=[]
        for 下标 in sorted(索引):
            结果.append(墙们[下标])
        return 结果

    @staticmethod
    def 展开时刻(准备:重复准备,日期们:list,锚点:int)->list:
        '日期配上全部时分秒。锚点之前的墙钟不进入 BYSETPOS'
        墙们=[]
        见过=set()
        for 日期 in 日期们:
            年,月,日=日期
            for 时 in 准备.小时表:
                for 分 in 准备.分钟表:
                    for 秒 in 准备.秒表:
                        墙=瞬间工具.公历转纪元毫秒(年,月,日,时,分,秒,0)
                        if 墙<锚点 or 墙 in 见过:
                            continue
                        见过.add(墙)
                        墙们.append(墙)
        墙们.sort()
        if 准备.位置表 is None:
            return 墙们
        return 重复枚举工具.选取位置(墙们,准备.位置表)

    @staticmethod
    def 周期墙(准备:重复准备,日期们:list,锚点:int,末:int)->tuple:
        '这个周期里不超过末墙的墙钟。后面还有更晚的墙钟时，第二项为 True'
        结果=[]
        for 墙 in 重复枚举工具.展开时刻(准备,日期们,锚点):
            if 墙>末:
                return 结果,True
            结果.append(墙)
        return 结果,False

    @staticmethod
    def 步进墙(墙:int,步长:int,末:int):
        '从对齐好的墙钟按固定毫秒步长向前'
        当前=墙
        while 当前<=末:
            yield 当前
            if 步长>末-当前:
                return
            当前+=步长

    @staticmethod
    def 枚举墙(准备:重复准备,锚点:int,截止:int):
        '从周期锚点起生成 UTC 形状的墙钟。截止和库能表示的最后墙钟都不可越过'
        末=准备.末墙
        if 截止<末:
            末=截止
        if 锚点>末:
            return
        if 准备.频率=='MINUTELY':
            yield from 重复枚举工具.步进墙(锚点,准备.间隔*60000,末)
            return
        if 准备.频率=='HOURLY':
            yield from 重复枚举工具.步进墙(锚点,准备.间隔*3600000,末)
            return
        字段=瞬间工具.纪元毫秒转公历(锚点)
        年,月,日=字段[0],字段[1],字段[2]
        if 准备.频率=='DAILY':
            当前=(年,月,日)
            while 瞬间工具.公历转纪元毫秒(当前[0],当前[1],当前[2],0,0,0,0)<=末:
                墙们,越界=重复枚举工具.周期墙(
                    准备,重复日期工具.日周期日期(准备,当前),锚点,末,
                )
                for 墙 in 墙们:
                    yield 墙
                if 越界:
                    return
                下一序=瞬间工具.公历到日序(当前[0],当前[1],当前[2])+准备.间隔
                当前=瞬间工具.日序转公历(下一序)
            return
        if 准备.频率=='WEEKLY':
            周起=重复日期工具.所在周起((年,月,日),准备.周始)
            while 瞬间工具.公历转纪元毫秒(周起[0],周起[1],周起[2],0,0,0,0)<=末:
                墙们,越界=重复枚举工具.周期墙(
                    准备,重复日期工具.周周期日期(准备,周起),锚点,末,
                )
                for 墙 in 墙们:
                    yield 墙
                if 越界:
                    return
                周起=瞬间工具.加公历日(周起,7*准备.间隔)
            return
        if 准备.频率=='MONTHLY':
            当前年=年
            当前月=月
            while 瞬间工具.公历转纪元毫秒(当前年,当前月,1,0,0,0,0)<=末:
                墙们,越界=重复枚举工具.周期墙(
                    准备,
                    重复日期工具.月周期日期(准备,当前年,当前月),
                    锚点,
                    末,
                )
                for 墙 in 墙们:
                    yield 墙
                if 越界:
                    return
                总月=当前年*12+(当前月-1)+准备.间隔
                当前年,月零=divmod(总月,12)
                当前月=月零+1
            return
        当前年=年
        while 瞬间工具.公历转纪元毫秒(当前年,1,1,0,0,0,0)<=末:
            墙们,越界=重复枚举工具.周期墙(
                准备,重复日期工具.年周期日期(准备,当前年),锚点,末,
            )
            for 墙 in 墙们:
                yield 墙
            if 越界:
                return
            当前年+=准备.间隔

    @staticmethod
    def 对齐下取(原点:int,值:int,步长:int)->int:
        '不大于值、且与原点相差整数步的最大点'
        return 原点+((值-原点)//步长)*步长

    @staticmethod
    def 周起日序(墙:int,周始:int)->int:
        '墙钟所在周的起始 Unix 日。Unix 日 0 是周四'
        日=墙//日毫秒
        return 日-((日+3-周始)%7)

    @staticmethod
    def 墙月序(墙:int)->int:
        '墙钟的绝对月号'
        字段=瞬间工具.纪元毫秒转公历(墙)
        return 字段[0]*12+(字段[1]-1)

    @staticmethod
    def 周期起点(准备:重复准备,墙:int)->int:
        '不晚于墙钟、且按 DTSTART 和 INTERVAL 对齐的周期起点'
        起=准备.起始墙
        间隔=准备.间隔
        if 准备.频率=='MINUTELY':
            return 重复枚举工具.对齐下取(起,墙,间隔*60000)
        if 准备.频率=='HOURLY':
            return 重复枚举工具.对齐下取(起,墙,间隔*3600000)
        if 准备.频率=='DAILY':
            return 重复枚举工具.对齐下取(
                起//日毫秒,墙//日毫秒,间隔,
            )*日毫秒
        if 准备.频率=='WEEKLY':
            return 重复枚举工具.对齐下取(
                重复枚举工具.周起日序(起,准备.周始),
                重复枚举工具.周起日序(墙,准备.周始),
                7*间隔,
            )*日毫秒
        if 准备.频率=='MONTHLY':
            月=重复枚举工具.对齐下取(
                重复枚举工具.墙月序(起),重复枚举工具.墙月序(墙),间隔,
            )
            年,月零=divmod(月,12)
            return 瞬间工具.公历转纪元毫秒(年,月零+1,1,0,0,0,0)
        年=重复枚举工具.对齐下取(
            瞬间工具.纪元毫秒转公历(起)[0],瞬间工具.纪元毫秒转公历(墙)[0],间隔,
        )
        return 瞬间工具.公历转纪元毫秒(年,1,1,0,0,0,0)

    @staticmethod
    def 周期锚点(准备:重复准备,墙:int)->int:
        '第一周期仍从原始 DTSTART 起，避免把起点之前的星期或日期算进来'
        if 墙<=准备.起始墙:
            return 准备.起始墙
        起点=重复枚举工具.周期起点(准备,墙)
        if 起点<准备.起始墙:
            return 准备.起始墙
        return 起点

    @staticmethod
    def 墙钟毫秒(瞬间:int,时区名:str)->int:
        '真实瞬间换成该时区的 UTC 形状墙钟'
        return 瞬间+时区工具.时区偏移毫秒(时区名,瞬间)

    @staticmethod
    def 墙转瞬间(墙:int,时区名:str)->int|None:
        'UTC 形状墙钟按较早一侧换回真实瞬间。缺口返回 None'
        年,月,日,时,分,秒,毫=瞬间工具.纪元毫秒转公历(墙)
        return 瞬间工具.解析本地瞬间(本地日历时刻(年,月,日,时,分,秒,毫),时区名)

    @staticmethod
    def 有候选(准备:重复准备)->bool:
        '一个日历周期内都没有墙钟时，后面的周期也不会有'
        if 准备.频率 in ('MINUTELY','HOURLY'):
            return True
        截止=准备.起始墙+准备.无效上限
        for 墙 in 重复枚举工具.枚举墙(准备,准备.起始墙,截止):
            return True
        return False


class 重复搜索工具:
    '从决策时刻前后扫描墙钟，产出最近一次与下一次的真实瞬间'
    @staticmethod
    def 扫描窗(准备:重复准备,起墙:int,决策:int)->发生窗:
        '在起墙之后找不晚于决策的最近一次，以及严格更晚的下一次'
        窗=发生窗()
        if 起墙>准备.末墙:
            return 窗
        界限=决策 if 决策<准备.上限 else 准备.上限
        界限墙=重复枚举工具.墙钟毫秒(界限,准备.时区)
        较低=[]
        上次有效=界限墙
        截止=准备.上限+日毫秒
        if 截止>准备.末墙:
            截止=准备.末墙
        for 墙 in 重复枚举工具.枚举墙(
                准备,重复枚举工具.周期锚点(准备,起墙),截止):
            if 墙<起墙:
                continue
            if 墙<=界限墙:
                较低.append(墙)
                continue
            if 墙>=准备.上限+日毫秒:
                break
            瞬间=重复枚举工具.墙转瞬间(墙,准备.时区)
            if 瞬间 is None:
                #连续落在缺口里的墙钟没有尽头时停下，避免沿夏令时缺口扫完整年界
                if 墙-上次有效>准备.无效上限:
                    break
                continue
            上次有效=墙
            if 瞬间<=界限:
                窗.最近=瞬间
                continue
            if 瞬间<=准备.上限:
                窗.下次=瞬间
            break
        if 窗.最近 is None:
            序号=len(较低)-1
            while 序号>=0:
                瞬间=重复枚举工具.墙转瞬间(较低[序号],准备.时区)
                if 瞬间 is not None and 瞬间<=界限:
                    窗.最近=瞬间
                    break
                序号-=1
        return 窗

    @staticmethod
    def 分发窗(准备:重复准备,已提交:int,决策:int)->发生窗:
        '从决策前两天开始，窗口每次加倍，直到找到到期发生或退回已提交墙钟'
        已提交墙=重复枚举工具.墙钟毫秒(已提交,准备.时区)
        界限=决策 if 决策<准备.上限 else 准备.上限
        界限墙=重复枚举工具.墙钟毫秒(界限,准备.时区)
        跨度=2*日毫秒
        while True:
            起墙=界限墙-跨度
            if 起墙<已提交墙:
                起墙=已提交墙
            窗=重复搜索工具.扫描窗(准备,起墙,决策)
            if 窗.最近 is not None or 起墙==已提交墙:
                return 窗
            if 跨度>准备.末墙-四位年下界毫秒:
                return 窗
            跨度*=2

    @staticmethod
    def 次数窗(准备:重复准备,决策:int,次数:int)->发生窗:
        '从 DTSTART 数够 COUNT 个不重复的真实瞬间，缺口不计数'
        窗=发生窗()
        剩余=次数
        上次有效=准备.起始墙
        for 墙 in 重复枚举工具.枚举墙(准备,准备.起始墙,准备.末墙):
            瞬间=重复枚举工具.墙转瞬间(墙,准备.时区)
            if 瞬间 is None:
                if 墙-上次有效>准备.无效上限:
                    break
                continue
            if 瞬间==窗.最近:
                continue
            上次有效=墙
            if 瞬间>决策:
                if 瞬间<=四位年上界毫秒:
                    窗.下次=瞬间
                break
            窗.最近=瞬间
            剩余-=1
            if 剩余<=0:
                break
        return 窗

    @staticmethod
    def 下次重复(准备:重复准备,之后:int)->str|None:
        '下一次严格晚于之后。有 COUNT 时必须从 DTSTART 重数，不能从中间周期起跳'
        if not 重复枚举工具.有候选(准备):
            return None
        if 准备.次数 is None:
            下次=重复搜索工具.扫描窗(
                准备,重复枚举工具.墙钟毫秒(之后,准备.时区),之后,
            ).下次
        else:
            下次=重复搜索工具.次数窗(准备,之后,准备.次数).下次
        if 下次 is None:
            return None
        return 瞬间工具.格式化四位年瞬间(下次)


class 重复规则(metaclass=解析元类):
    '两行 DTSTART/RRULE。时区以 DTSTART 为准，Z 开头的是 UTC'
    def __init__(自身,准备:重复准备):
        '准备对象已经完成语法、组合和代价校验'
        自身.表达式=准备.规范文本
        自身.时区=准备.时区
        自身.准备=准备

    @classmethod
    def 解析(类,文本:object,拒绝无效集合位置:bool=False)->重复规则:
        '校验语法、时区和一个周期里的候选数量。失败时按原因抛出规则错误'
        return 类(重复规则解析工具.准备重复规则(文本,拒绝无效集合位置))

    @classmethod
    def 从原始(类,文本:object)->重复规则:
        '按默认选项解析 RRULE 文本'
        return 类.解析(文本)

    def 下次(自身,毫秒:object)->str|None:
        '严格晚于毫秒的下一次。没有更多发生时返回 None'
        if not 瞬间工具.是否四位年瞬间(毫秒):
            raise 发生计算错误('重复规则下界必须是四位年瞬间')
        return 重复搜索工具.下次重复(自身.准备,毫秒)

    def 解析发生(自身,计划于文本:object,接受于毫秒:object)->到期发生:
        '最近到期不得早于已提交计划于，下一次严格晚于接受于'
        已提交=到期决策工具.解析重复决策(计划于文本,接受于毫秒)
        准备=自身.准备
        if 准备.次数 is None:
            窗=重复搜索工具.分发窗(准备,已提交,接受于毫秒)
        else:
            窗=重复搜索工具.次数窗(准备,接受于毫秒,准备.次数)
        最近=窗.最近
        if 最近 is None or 最近<已提交:
            最近=已提交
        发生时刻=瞬间工具.格式化四位年瞬间(最近)
        if 发生时刻 is None:
            raise 发生计算错误('到期时刻无法写成四位年瞬间')
        下次=None
        if 窗.下次 is not None:
            下次=瞬间工具.格式化四位年瞬间(窗.下次)
        return 到期发生(发生时刻,下次)
