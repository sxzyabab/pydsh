'五字段 cron 的解析与中文句子'
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from ....工具.时间 import 月名
lazy from ..异常 import 定时不变式错误
__all__=['定时解析','定时字段规格','定时字段命中','日程日句','日程时刻句','字段规格','时刻列举上限']


@数据类(frozen=True)
class 定时字段规格:
    '五字段 cron 里一列的最小、最大、个数，以及可选的折叠上限'
    最小:int
    最大:int
    个数:int
    折叠上限:int|None=None


@数据类(frozen=True)
class 定时字段命中:
    '一列展开后的值、是否星号、是否铺满、是否不限'
    值列:tuple
    星号:bool
    全满:bool
    不限:bool


@数据类(frozen=True)
class 日程日句:
    '频率句子里的日子。每天为真时时刻可以自己成句'
    每天:bool
    文本:str


@数据类(frozen=True)
class 日程时刻句:
    '频率句子里的时刻。间隔为真时这句话自己就是重复'
    间隔:bool
    文本:str
    拼接:str


@数据类(frozen=True)
class 定时解析:
    '''五字段展开后的分、时、日、月、星期，以及由它生成的句子。
    值列按字段最小到最大升序，星期 7 已折回 0。'''
    分钟:定时字段命中
    小时:定时字段命中
    月日:定时字段命中
    月份:定时字段命中
    星期:定时字段命中

    @classmethod
    def 从文本(类,表达式:object)->定时解析|None:
        '解析宿主接受的五字段表达式。不合格返回 None'
        #空串、首尾空白或不是五字段都不收
        if not isinstance(表达式,str) or len(表达式)==0 or 表达式.strip()!=表达式:
            return None
        字段=re.split(r'\s+',表达式)
        if len(字段)!=5:
            return None
        #逐字段展开，星期 7 折回最小
        解析=[]
        for 序 in range(5):
            规格=字段规格[序]
            原文=字段[序]
            命中=set()
            坏=False
            for 元素 in 原文.split(','):
                值列=类.元素值(元素,规格)
                if 值列 is None:
                    坏=True
                    break
                折叠=规格.折叠上限
                for 值 in 值列:
                    命中.add(规格.最小 if 值==折叠 else 值)
            if 坏:
                解析.append(None)
                continue
            值列=tuple(sorted(命中))
            星号=原文.startswith('*')
            全满=len(值列)==规格.个数
            解析.append(定时字段命中(
                值列=值列,星号=星号,全满=全满,不限=星号 and 全满,
            ))
        #任一字段坏了就整条不算
        if None in 解析:
            return None
        return 类(分钟=解析[0],小时=解析[1],月日=解析[2],月份=解析[3],星期=解析[4])

    def 预览(自身)->str:
        '把解析结果说成一句中文'
        日=自身.日句()
        时=自身.时刻句()
        if 日.每天 and 时.间隔:
            return 时.文本
        return 日.文本+' '+时.拼接

    def 日句(自身)->日程日句:
        '这一条规则命中哪些天'
        月份=自身.月份后缀()
        星期=自身.星期文本()
        日=自身.数字列表(自身.月日.值列)
        月日=自身.月日
        周=自身.星期
        if 月日.星号 or 周.星号:
            if 月日.全满 and 周.全满:
                return 日程日句(每天=月份=='',文本='每天'+月份)
            if 月日.全满:
                return 日程日句(每天=False,文本=星期+月份)
            if 周.全满:
                return 日程日句(每天=False,文本='每月 '+日+' 日'+月份)
            return 日程日句(每天=False,文本='每月 '+日+' 日且'+星期+月份)
        if 月日.全满 or 周.全满:
            return 日程日句(每天=月份=='',文本='每天'+月份)
        return 日程日句(每天=False,文本='每月 '+日+' 日或'+星期+月份)

    def 时刻句(自身)->日程时刻句:
        '一天里的时刻。间隔为真时这句话自己就是重复'
        #小时不限时，按分钟步长说成重复
        步=None if 自身.分钟.不限 else 自身.全范围步(自身.分钟.值列,0,59)
        if 自身.小时.不限:
            if 自身.分钟.不限:
                return 日程时刻句(间隔=True,文本='每分钟',拼接='每分钟')
            if 步 is not None and 步>=2:
                文='每 '+str(步)+' 分钟'
                return 日程时刻句(间隔=True,文本=文,拼接=文)
            if len(自身.分钟.值列)==1 and 自身.分钟.值列[0]==0:
                return 日程时刻句(间隔=True,文本='每小时',拼接='每小时')
            分钟=自身.数字列表(自身.分钟.值列)
            文='每小时的第 '+分钟+' 分钟'
            return 日程时刻句(间隔=False,文本=文,拼接=文)
        #指定小时后，按步长或钟点列举
        小时=自身.小时文本()
        if 自身.分钟.不限:
            文=小时+' 点的每分钟'
            return 日程时刻句(间隔=False,文本=文,拼接=文)
        if 步 is not None and 步>=2:
            文=小时+' 点内每 '+str(步)+' 分钟'
            return 日程时刻句(间隔=False,文本=文,拼接=文)
        小时步=自身.全范围步(自身.小时.值列,0,23)
        if len(自身.分钟.值列)==1 and 自身.分钟.值列[0]==0 and 小时步 is not None and 小时步>=2:
            文='每 '+str(小时步)+' 小时'
            return 日程时刻句(间隔=True,文本=文,拼接=文)
        时刻=[]
        for 时 in 自身.小时.值列:
            for 分 in 自身.分钟.值列:
                时刻.append(自身.两位(时)+':'+自身.两位(分))
        if len(时刻)<=时刻列举上限:
            文='、'.join(时刻)
        else:
            文=小时+' 点的第 '+自身.数字列表(自身.分钟.值列)+' 分钟'
        return 日程时刻句(间隔=False,文本=文,拼接=文)

    def 小时文本(自身)->str:
        '连续小时写成范围，否则列举'
        值列=自身.小时.值列
        小时=[自身.两位(值) for 值 in 值列]
        连续=len(小时)>=2 and 值列[-1]-值列[0]==len(值列)-1
        if 连续:
            return 小时[0]+' 至 '+小时[-1]
        return '、'.join(小时)

    def 星期文本(自身)->str:
        '星期名。连续三天以上收成范围'
        值列=自身.星期.值列
        国际=sorted(7 if 值==0 else 值 for 值 in 值列)
        段文=[]
        for 段 in 自身.连续段(国际):
            if len(段)>=3:
                段文.append(自身.星期名(段[0])+'至'+自身.星期名(段[-1]))
            else:
                段文.append('、'.join(自身.星期名(日) for 日 in 段))
        return '、'.join(段文)

    def 月份后缀(自身)->str:
        '不是十二个月才加月份后缀。月名在进程内取，不读页面 Intl'
        值列=自身.月份.值列
        if len(值列)==12:
            return ''
        return '（'+'、'.join(月名[月-1] for 月 in 值列)+'）'

    @staticmethod
    def 星期名(日:int)->str:
        '周几'
        return '周'+定时解析.定时下标('一二三四五六日',日-1)

    @staticmethod
    def 定时下标(值列:str|tuple|list,下标:int)->str|int:
        '调用方已经保证下标在长度内'
        if 下标<0 or 下标>=len(值列):
            raise 定时不变式错误('cron 说明读到了数组范围外的下标')
        return 值列[下标]

    @staticmethod
    def 两位(值:int)->str:
        '至少两位'
        文=str(值)
        if len(文)<2:
            return '0'+文
        return 文

    @staticmethod
    def 升序范围(起:int,止:int,步:int)->tuple:
        '含端点的等差数列'
        值列=[]
        值=起
        while 值<=止:
            值列.append(值)
            值=值+步
        return tuple(值列)

    @staticmethod
    def 字段值(文本:str,规格:定时字段规格)->int|None:
        '读一个落在字段范围内的整数'
        if not 文本.isdigit():
            return None
        值=int(文本)
        if 值<规格.最小 or 值>规格.最大:
            return None
        return 值

    @staticmethod
    def 字段步(文本:str)->int|None:
        '读一个正整数步长'
        if not 文本.isdigit():
            return None
        值=int(文本)
        if 值<1:
            return None
        return 值

    @classmethod
    def 元素值(类,元素:str,规格:定时字段规格)->tuple|None:
        '把一个逗号段展开成命中的值'
        #空段拒绝；星号从最小铺到最大
        if len(元素)==0:
            return None
        if 元素=='*':
            return 类.升序范围(规格.最小,规格.最大,1)
        if 元素.startswith('*'):
            匹配=步进表达式.match(元素)
            if 匹配 is None:
                return None
            步=类.字段步(匹配.group('step'))
            if 步 is None:
                return None
            return 类.升序范围(规格.最小,规格.最大,步)
        #单值或起止范围，范围可以再带步长
        匹配=元素表达式.match(元素)
        if 匹配 is None:
            return None
        起=类.字段值(匹配.group('start'),规格)
        if 起 is None:
            return None
        止文=匹配.group('end')
        if 止文 is None:
            if 匹配.group('step') is not None:
                return None
            return (起,)
        止=类.字段值(止文,规格)
        if 止 is None or 起>止:
            return None
        步文=匹配.group('step')
        步=1 if 步文 is None else 类.字段步(步文)
        if 步 is None:
            return None
        return 类.升序范围(起,止,步)

    @classmethod
    def 连续段(类,值列:list|tuple)->tuple:
        '把升序值切成连续段，每段是升序元组'
        段列=[]
        for 值 in 值列:
            if len(段列)>0 and 段列[-1][-1]+1==值:
                段列[-1].append(值)
            else:
                段列.append([值])
        return tuple(tuple(段) for 段 in 段列)

    @staticmethod
    def 数字列表(值列:tuple|list)->str:
        '用顿号接数字'
        return '、'.join(str(值) for 值 in 值列)

    @classmethod
    def 全范围步(类,值列:tuple,最小:int,最大:int)->int|None:
        '覆盖整段且等步长时返回步长'
        if len(值列)<2:
            return None
        首=值列[0]
        if 首!=最小:
            return None
        步=值列[1]-首
        for 序 in range(1,len(值列)):
            if 值列[序]-值列[序-1]!=步:
                return None
        if 值列[-1]+步>最大:
            return 步
        return None


字段规格=(
    定时字段规格(最小=0,最大=59,个数=60),
    定时字段规格(最小=0,最大=23,个数=24),
    定时字段规格(最小=1,最大=31,个数=31),
    定时字段规格(最小=1,最大=12,个数=12),
    定时字段规格(最小=0,最大=7,个数=7,折叠上限=7),
)
步进表达式=re.compile(r'^\*/(?P<step>\d+)$',re.ASCII)
元素表达式=re.compile(r'^(?P<start>\d+)(?:-(?P<end>\d+))?(?:/(?P<step>\d+))?$',re.ASCII)
时刻列举上限=6
