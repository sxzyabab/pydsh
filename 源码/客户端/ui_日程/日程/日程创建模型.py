'从 schedule_create 的结果 JSON 取出任务。坏数据返回空，不抛'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from json import loads as 解码
lazy from .日程格式 import 日程记录

__all__=['日程创建卡模型','创建卡内容']


@数据类(frozen=True)
class 创建卡内容:
    '回合里一张创建卡要画的东西。任务缺席时只留标题与工具原文'
    任务:日程记录|None
    标题:str
    原文:str|None


class 日程创建卡模型:
    '把回合里的 schedule_create 块读成卡片内容'

    @staticmethod
    def 读(块:dict,工具名:str)->创建卡内容:
        '已结束的结果取出任务。还在跑就用参数里的标题，没有就用工具名'
        已结束='kind' in 块
        if 已结束:
            调用=块.get('call') if isinstance(块.get('call'),dict) else {}
            参数原文=调用.get('argsRaw') if isinstance(调用.get('argsRaw'),str) else ''
        else:
            参数原文=块.get('argsRaw') if 块.get('phase')=='start' and isinstance(块.get('argsRaw'),str) else ''
        输出=None
        if 已结束:
            内容=块.get('content')
            if isinstance(内容,list) and len(内容)==1:
                首=内容[0]
                if (isinstance(首,dict) and 首.get('type')=='text'
                        and isinstance(首.get('text'),str) and 首['text']!=''):
                    输出=首['text']
        任务=None
        if 已结束:
            任务=日程创建卡模型.收窄记录(日程创建卡模型.解析json('' if 输出 is None else 输出))
        if 任务 is not None:
            return 创建卡内容(任务=任务,标题=任务.标题,原文=输出)
        解析=日程创建卡模型.解析json(参数原文)
        待定=None
        if isinstance(解析,dict):
            if isinstance(解析.get('title'),str) and 解析['title'].strip()!='':
                待定=解析['title'].strip()
            elif isinstance(解析.get('prompt'),str):
                行=日程创建卡模型.首行(解析['prompt'])
                if 行!='':
                    待定=行
        return 创建卡内容(任务=None,标题=工具名 if 待定 is None else 待定,原文=输出)

    @staticmethod
    def 解析json(文本:str)->object:
        '不是 JSON 就返回 None'
        try:
            return 解码(文本)
        except ValueError:
            return None

    @staticmethod
    def 首行(文本:str)->str:
        '指令的第一行，去掉两端空白'
        下标=0
        长度=len(文本)
        while 下标<长度:
            if 文本[下标]=='\n' or 文本[下标]=='\r':
                break
            下标=下标+1
        return 文本[:下标].strip()

    @staticmethod
    def 收窄记录(值:object)->日程记录|None:
        '缺身份或不完整的规则返回 None。旧结果没有标题时用指令首行'
        #缺身份、空指令、没有计划时间，或标题和首行都空，就不要
        if not isinstance(值,dict):
            return None
        标识=值.get('id')
        指令=值.get('prompt')
        计划于=值.get('scheduledAt')
        种类=值.get('kind')
        if not isinstance(标识,str) or 标识=='':
            return None
        if not isinstance(指令,str) or 指令=='':
            return None
        if not isinstance(计划于,str):
            return None
        标题=值.get('title')
        if not (isinstance(标题,str) and 标题.strip()!=''):
            标题=日程创建卡模型.首行(指令)
        if 标题=='':
            return None
        #after、every、daily、weekly、cron 各自要齐自己的字段，at 只留公共字段
        公共={'标识':标识,'标题':标题,'正文':指令,'种类':种类,'计划于':计划于}
        if 种类=='after':
            秒=值.get('afterSeconds')
            if not isinstance(秒,(int,float)) or isinstance(秒,bool):
                return None
            return 日程记录(**公共)
        if 种类=='at':
            return 日程记录(**公共)
        if 种类=='every':
            秒=值.get('everySeconds')
            if not isinstance(秒,(int,float)) or isinstance(秒,bool):
                return None
            return 日程记录(间隔秒=int(秒),**公共)
        if 种类=='daily':
            if not isinstance(值.get('time'),str) or not isinstance(值.get('timeZone'),str):
                return None
            return 日程记录(时刻=值['time'],时区=值['timeZone'],**公共)
        if 种类=='weekly':
            星期=值.get('weekdays')
            if not isinstance(值.get('time'),str) or not isinstance(值.get('timeZone'),str):
                return None
            if not isinstance(星期,list) or not all(
                    isinstance(项,(int,float)) and not isinstance(项,bool) for 项 in 星期):
                return None
            return 日程记录(
                时刻=值['time'],时区=值['timeZone'],
                星期=tuple(int(项) for 项 in 星期),**公共,
            )
        if 种类=='cron':
            if not isinstance(值.get('expression'),str) or not isinstance(值.get('timeZone'),str):
                return None
            return 日程记录(表达式=值['expression'],时区=值['timeZone'],**公共)
        if 种类=='rrule':
            if not isinstance(值.get('rrule'),str):
                return None
            return 日程记录(重复规则=值['rrule'],**公共)
        return None
