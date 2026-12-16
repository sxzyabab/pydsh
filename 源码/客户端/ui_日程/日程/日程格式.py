'会话和宿主目录共用的频率、下次运行和排序。全部文本在进程内算完，不读页面上的 Intl 与 Date'
import re
import time as 时间模块
from dataclasses import dataclass as 数据类
from ....工具.时间 import (
    解析瞬间,本地时刻,时区清单 as 全部区名,时区偏移分钟,时区标签,
    月日文本,年月日时刻文本,
)
from ....基础设施.通用工具 import 当前毫秒
from ..任务.任务定时 import 定时预览,解析定时表达式

__all__=['任务名','时区标签','时区名','时区选项','记录时区','格式化日程频率','格式化下次运行','下次运行两段','格式化相对','排序日程记录']

秒毫秒=1000

@数据类(frozen=True)
class 时间单位:
    '相对时间用的单位标识和它的秒数'
    单位:str
    秒数:int


@数据类(frozen=True)
class 时区偏移项:
    '排序用的时区标识和当前偏移分钟'
    时区标识:object
    偏移:object


@数据类(frozen=True)
class 日程序项:
    '排序用的原记录、原下标和目标毫秒'
    记录:object
    原下标:int
    时刻:object


@数据类(frozen=True)
class 运行两段:
    '绝对时刻，以及括号里的相对距离'
    绝对:str
    相对:str

秒单位=时间单位(单位='second',秒数=1)
单位秒表=[
    时间单位(单位='day',秒数=86400),
    时间单位(单位='hour',秒数=3600),
    时间单位(单位='minute',秒数=60),
    秒单位,
]
单位名={'day':'天','hour':'小时','minute':'分钟','second':'秒'}
星期字='一二三四五六日'
回退时区='UTC'


def 任务名(记录):
    '用存下来的标题'
    return 记录['title']


def 时钟文字(时间):
    '去掉小数秒，整分再去掉秒'
    return re.sub(r':00$','',re.sub(r'\.\d+$','',时间))


def 时区名(时区,系统,毫秒=None):
    '是本机时区时在后面加上（系统）'
    名=时区标签(时区,毫秒)
    if 时区==系统:
        return 名+'（系统）'
    return 名


def 时区选项(已存,系统,毫秒=None):
    '菜单顺序：本机时区，再按当前偏移和标识排'
    去重=[]
    for 项 in [回退时区]+全部区名()+[已存]:
        if 项 is None or 项 in 去重:
            continue
        去重.append(项)
    候选=[项 for 项 in 去重 if 项!=系统]
    带偏移=[]
    for 项 in 候选:
        偏移=时区偏移分钟(项,毫秒)
        带偏移.append(时区偏移项(时区标识=项,偏移=float('inf') if 偏移 is None else 偏移))

    def 排序键(项):
        '先按偏移，再按标识'
        return (项.偏移,项.时区标识)

    带偏移.sort(key=排序键)
    return [系统]+[项.时区标识 for 项 in 带偏移]


def 记录时区(记录):
    '每天、每周、cron 才有规则时区'
    种类=记录['kind']
    if 种类 in ('after','at','every'):
        return None
    if 种类 in ('daily','weekly','cron'):
        return 记录['timeZone']
    raise ValueError('日程格式记录不认识：'+repr(记录))


def 格式化日程频率(记录,系统=None,提醒目录=False):
    '按存下的规则写频率。系统是设备时区，等于规则时区时省略括号'
    #单次在提醒目录写单次，别处写仅一次
    种类=记录['kind']
    if 种类=='after' or 种类=='at':
        if 提醒目录:
            return '单次'
        return '仅一次'
    #能解析的 cron 用中文句，时区与设备不同才加括号
    if 种类=='cron':
        解析=解析定时表达式(记录['expression'])
        if 解析 is not None:
            规则=定时预览(解析)
            if 记录['timeZone']==系统:
                return 规则
            return 规则+'（'+时区标签(记录['timeZone'])+'）'
        if 记录['timeZone']==系统:
            return 'Cron '+记录['expression']
        return 'Cron '+记录['expression']+'（'+时区标签(记录['timeZone'])+'）'
    #每天和每周带时钟，时区不同才加括号
    if 种类=='daily':
        时间=时钟文字(记录['time'])
        if 记录['timeZone']==系统:
            return '每天 '+时间
        return '每天 '+时间+'（'+时区标签(记录['timeZone'])+'）'
    if 种类=='weekly':
        星期名=[]
        for 日 in 记录['weekdays']:
            下标=日-1
            星期名.append(星期字[下标] if 0<=下标<len(星期字) else '一')
        星期='、'.join(星期名)
        时间=时钟文字(记录['time'])
        if 记录['timeZone']==系统:
            return '每周'+星期+' '+时间
        return '每周'+星期+' '+时间+'（'+时区标签(记录['timeZone'])+'）'
    #间隔取能整除的最大单位
    if 种类=='every':
        选中=秒单位
        for 候选 in 单位秒表:
            if 记录['everySeconds']%候选.秒数!=0:
                continue
            选中=候选
            break
        值=记录['everySeconds']/选中.秒数
        if 值==int(值):
            值=int(值)
        单位=单位名[选中.单位]
        if 提醒目录:
            return str(值)+单位+'一次'
        return '每 '+str(值)+' '+单位
    raise ValueError('日程格式记录不认识：'+repr(记录))


def 格式化下次运行(计划于,时区=None,此刻毫秒=None):
    '月日加时刻。跨年才带年。解析不了就返回原文'
    毫秒=解析瞬间(计划于)
    if 毫秒 is None:
        return 计划于
    if 此刻毫秒 is None:
        此刻毫秒=int(时间模块.time()*1000)
    if 本地时刻(毫秒,时区).year==本地时刻(此刻毫秒,时区).year:
        return 月日文本(毫秒,时区)
    return 年月日时刻文本(毫秒,时区)


def 格式化绝对(计划于,时区=None):
    '设备时区里的绝对时刻，精确到分钟'
    毫秒=解析瞬间(计划于)
    if 毫秒 is None:
        return 计划于
    return 月日文本(毫秒,时区)


def 格式化相对(计划于,现在):
    '用最大的自然时钟单位说相对时间'
    毫秒=解析瞬间(计划于)
    if 毫秒 is None:
        return 计划于
    差=毫秒-现在
    if 差==0:
        return '现在到期'
    绝对秒=abs(差)/秒毫秒
    选中=秒单位
    for 候选 in 单位秒表:
        if 绝对秒>=候选.秒数:
            选中=候选
            break
    if 差>0:
        值=绝对秒/选中.秒数
        值=int(值) if 值==int(值) else int(值)+1
    else:
        值=int(绝对秒/选中.秒数)
    if 值<1:
        值=1
    单位=单位名[选中.单位]
    if 差>0:
        return str(值)+单位+'后'
    return '已逾期 '+str(值)+单位


def 下次运行两段(计划于,现在,时区=None):
    '设备时区戳和括号里的距离'
    return 运行两段(
        绝对=格式化绝对(计划于,时区),
        相对='('+格式化相对(计划于,现在)+')',
    )


def 排序日程记录(记录列,现在):
    '逾期在前，其余按目标时间升序。并列保持原顺序'
    带序=[]
    序=0
    for 记录 in 记录列:
        毫秒=解析瞬间(记录['scheduledAt'])
        if 毫秒 is None:
            毫秒=float('inf')
        带序.append(日程序项(记录=记录,原下标=序,时刻=毫秒))
        序=序+1

    def 键(项):
        '逾期优先，再按时间，再按原下标'
        逾期=1 if 项.时刻<=现在 else 0
        return (-逾期,项.时刻,项.原下标)

    带序.sort(key=键)
    return [项.记录 for 项 in 带序]
