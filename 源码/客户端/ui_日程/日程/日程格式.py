'''会话和宿主目录共用的记录形状、频率句子、下次运行与排序。
全部文本在进程内算完，不读页面上的 Intl 与 Date。'''
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from ....工具.时间 import (
    瞬间工具,时区工具,时间文本工具,
    重复规则,时间规则错误,
)
lazy from ....工具.值 import 解析数据类,字段
lazy from ....基础设施.通用工具 import 当前毫秒
lazy from ..异常 import 日程错误
lazy from ..任务.任务定时 import 定时解析

__all__=[
    '日程记录','运行两段','时区偏移项','时间单位','日程格式工具',
    '秒单位','单位秒表','单位名','星期字','回退时区','秒毫秒',
]

秒毫秒=1000
回退时区='UTC'
星期字='一二三四五六日'


@数据类(frozen=True)
class 时间单位:
    '相对时间用的单位标识和它的秒数'
    单位:str
    秒数:int


@数据类(frozen=True)
class 时区偏移项:
    '排序用的时区标识和当前偏移分钟'
    时区标识:str
    偏移:float


@数据类(frozen=True)
class 运行两段:
    '绝对时刻，以及括号里的相对距离'
    绝对:str
    相对:str


秒单位=时间单位(单位='second',秒数=1)
单位秒表=(
    时间单位(单位='day',秒数=86400),
    时间单位(单位='hour',秒数=3600),
    时间单位(单位='minute',秒数=60),
    秒单位,
)
单位名={'day':'天','hour':'小时','minute':'分钟','second':'秒'}


@解析数据类(错误=日程错误)
class 日程记录:
    '''一条任务在界面这一侧的只读形状。
    种类取 after、at、every、daily、weekly、cron、rrule。
    时区、时刻、表达式、重复规则、间隔秒只有对应种类才有值，其余为 None；
    星期只有 weekly 才有值，其余是空元组。
    目录项里的 afterSeconds 界面一处不读，因而不收进这里。'''
    标识:str=字段(键名='id')
    标题:str=字段(键名='title')
    正文:str=字段(键名='prompt')
    种类:str=字段(键名='kind')
    计划于:str=字段(键名='scheduledAt')
    状态:str=字段(键名='status',默认值='active')
    时区:str|None=字段(键名='timeZone',默认值=None)
    时刻:str|None=字段(键名='time',默认值=None)
    星期:tuple[int,...]=字段(键名='weekdays',默认值=())
    表达式:str|None=字段(键名='expression',默认值=None)
    重复规则:str|None=字段(键名='rrule',默认值=None)
    间隔秒:int|None=字段(键名='everySeconds',默认值=None)
    会话标识:str|None=字段(键名='sessionId',默认值=None)
    更新于:str|None=字段(键名='updatedAt',默认值=None)

    @classmethod
    def 从目录项(类,项:object)->日程记录:
        '''宿主目录项按存储键读一次，之后本包只读对象。
        目录项是 日程/日程 的对外出口；状态在这里压成 active 或 inactive，
        会话标识取自目标。'''
        if type(项) is not dict:
            raise 日程错误('目录项必须是 dict')
        种类=项['kind']
        if 种类 not in ('after','at','every','daily','weekly','cron','rrule'):
            raise 日程错误('目录项的种类不在闭合集合里：'+str(种类))
        会话标识=None
        目标=项['target'] if 'target' in 项 else None
        if isinstance(目标,dict) and 目标.get('kind') in ('session','new_once'):
            会话标识=目标.get('sessionId')
        有效={
            'id':项['id'],
            'title':项['title'],
            'prompt':项['prompt'],
            'kind':种类,
            'scheduledAt':项['scheduledAt'],
            'status':'active' if 项.get('status')=='active' else 'inactive',}
        if 'timeZone' in 项:
            有效['timeZone']=项['timeZone']
        if 'time' in 项:
            有效['time']=项['time']
        if 'weekdays' in 项:
            有效['weekdays']=list(项['weekdays'])
        if 'expression' in 项:
            有效['expression']=项['expression']
        if 'rrule' in 项:
            有效['rrule']=项['rrule']
        if 'everySeconds' in 项:
            有效['everySeconds']=项['everySeconds']
        if 会话标识 is not None:
            有效['sessionId']=会话标识
        if 'updatedAt' in 项:
            有效['updatedAt']=项['updatedAt']
        return 类.解析(有效)

    def 规则时区(自身)->str|None:
        '规则时区。rrule 的时区写在规则文本里，其余没有时区字段的种类没有规则时区'
        if 自身.种类 in ('after','at','every'):
            return None
        if 自身.种类 in ('daily','weekly','cron'):
            return 自身.时区
        if 自身.种类=='rrule':
            try:
                return 重复规则.解析(自身.重复规则).时区
            except 时间规则错误 as 错误:
                raise 日程错误('重复规则无法解析：'+自身.标识) from 错误
        raise 日程错误('日程记录的种类不在闭合集合里：'+自身.种类)

    def 频率文本(自身,系统:str|None=None,提醒目录:bool=False)->str:
        '按存下的规则写频率。系统是设备时区，等于规则时区时省略括号'
        if 自身.种类=='after' or 自身.种类=='at':
            return '单次' if 提醒目录 else '仅一次'
        if 自身.种类=='rrule':
            return '自定义'
        #能解析的 cron 用中文句，时区与设备不同才加括号
        if 自身.种类=='cron':
            解析=定时解析.从文本(自身.表达式)
            if 解析 is not None:
                if 自身.时区==系统:
                    return 解析.预览()
                return 解析.预览()+'（'+时区工具.时区标签(自身.时区)+'）'
            if 自身.时区==系统:
                return 'Cron '+自身.表达式
            return 'Cron '+自身.表达式+'（'+时区工具.时区标签(自身.时区)+'）'
        #每天和每周带时钟，时区不同才加括号
        if 自身.种类=='daily':
            时间=日程格式工具.短时刻文本(自身.时刻)
            if 自身.时区==系统:
                return '每天 '+时间
            return '每天 '+时间+'（'+时区工具.时区标签(自身.时区)+'）'
        if 自身.种类=='weekly':
            星期名=[]
            for 日 in 自身.星期:
                下标=日-1
                星期名.append(星期字[下标] if 0<=下标<len(星期字) else '一')
            星期='、'.join(星期名)
            时间=日程格式工具.短时刻文本(自身.时刻)
            if 自身.时区==系统:
                return '每周'+星期+' '+时间
            return '每周'+星期+' '+时间+'（'+时区工具.时区标签(自身.时区)+'）'
        #间隔取能整除的最大单位
        if 自身.种类=='every':
            选中=秒单位
            for 候选 in 单位秒表:
                if 自身.间隔秒%候选.秒数!=0:
                    continue
                选中=候选
                break
            值=自身.间隔秒/选中.秒数
            if 值==int(值):
                值=int(值)
            单位=单位名[选中.单位]
            if 提醒目录:
                return str(值)+单位+'一次'
            return '每 '+str(值)+' '+单位
        raise 日程错误('日程记录的种类不在闭合集合里：'+自身.种类)

    @staticmethod
    def 排序(记录表:tuple|list,现在:int|float)->tuple:
        '逾期在前，其余按目标时间升序。并列保持原顺序'
        带序=[]
        序=0
        for 记录 in 记录表:
            毫秒=瞬间工具.解析瞬间(记录.计划于)
            if 毫秒 is None:
                毫秒=float('inf')
            带序.append((1 if 毫秒<=现在 else 0,毫秒,序,记录))
            序=序+1
        带序.sort(key=日程格式工具.逾期键)
        return tuple(项[3] for 项 in 带序)


class 日程格式工具:
    '计划于文本的绝对、相对与跨年写法，以及时区菜单的排序'

    @staticmethod
    def 逾期键(项:tuple)->tuple:
        '逾期优先，再按时间，再按原下标'
        return (-项[0],项[1],项[2])

    @staticmethod
    def 短时刻文本(时间:str)->str:
        '去掉小数秒，整分再去掉秒'
        return re.sub(r':00\Z','',re.sub(r'\.[0-9]+\Z','',时间))

    @staticmethod
    def 时区名(时区:str,系统:str,毫秒:int|float|None=None)->str:
        '是本机时区时在后面加上（系统）'
        名=时区工具.时区标签(时区,毫秒)
        if 时区==系统:
            return 名+'（系统）'
        return 名

    @staticmethod
    def 时区选项(已存:str|None,系统:str,毫秒:int|float|None=None)->tuple:
        '菜单顺序：本机时区，再按当前偏移和标识排'
        去重=[]
        for 项 in (回退时区,*时区工具.时区清单(),已存):
            if 项 is None or 项 in 去重:
                continue
            去重.append(项)
        带偏移=[]
        for 项 in 去重:
            if 项==系统:
                continue
            偏移=时区工具.时区偏移分钟(项,毫秒)
            带偏移.append(时区偏移项(时区标识=项,偏移=float('inf') if 偏移 is None else 偏移))

        def 排序键(项:时区偏移项)->tuple:
            '先按偏移，再按标识'
            return (项.偏移,项.时区标识)

        带偏移.sort(key=排序键)
        return (系统,*(项.时区标识 for 项 in 带偏移))

    @staticmethod
    def 格式化下次运行(计划于:str,时区:str|None=None,此刻毫秒:int|float|None=None)->str:
        '月日加时刻。跨年才带年。解析不了就返回原文'
        毫秒=瞬间工具.解析瞬间(计划于)
        if 毫秒 is None:
            return 计划于
        if 此刻毫秒 is None:
            此刻毫秒=当前毫秒()
        if 时区工具.本地时刻(毫秒,时区).year==时区工具.本地时刻(此刻毫秒,时区).year:
            return 时间文本工具.月日文本(毫秒,时区)
        return 时间文本工具.年月日时刻文本(毫秒,时区)

    @staticmethod
    def 格式化绝对(计划于:str,时区:str|None=None)->str:
        '设备时区里的绝对时刻，精确到分钟'
        毫秒=瞬间工具.解析瞬间(计划于)
        if 毫秒 is None:
            return 计划于
        return 时间文本工具.月日文本(毫秒,时区)

    @staticmethod
    def 格式化相对(计划于:str,现在:int|float)->str:
        '用最大的自然时钟单位说相对时间'
        毫秒=瞬间工具.解析瞬间(计划于)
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

    @staticmethod
    def 下次运行两段(计划于:str,现在:int|float,时区:str|None=None)->运行两段:
        '设备时区戳和括号里的距离'
        return 运行两段(
            绝对=日程格式工具.格式化绝对(计划于,时区),
            相对='('+日程格式工具.格式化相对(计划于,现在)+')',
        )
