'报告节奏、界面语言和进度小数。模型可见的语言句子保持上游英文'
from __future__ import annotations
__all__=[
    '配置标识','分钟毫秒','提示上限','默认报告节奏间隔毫秒','默认报告节奏因子','历史毫秒','批注上限',
    '输出语言表','语言选项','语言文本','进度精度选项','策略工具',
]

配置标识='timeline-experimental'
分钟毫秒=60000
提示上限=32768
默认报告节奏间隔毫秒=15*分钟毫秒
默认报告节奏因子=(4,4)
历史毫秒=7*24*60*分钟毫秒
批注上限=512
输出语言表=('en','zh-CN','ja','es','fr','de','ru','pt')
语言选项=('ui',)+输出语言表
进度精度选项=(0,1,2,3)
语言文本={
    'en':{
        'label':'English',
        'noActivity':'No activity.',
        'priority':'Timeline priority changed',
    },
    'zh-CN':{
        'label':'简体中文',
        'noActivity':'无活动。',
        'priority':'时间线优先级已更改',
    },
    'ja':{
        'label':'日本語',
        'noActivity':'活動はありません。',
        'priority':'タスクの優先度が変更されました',
    },
    'es':{
        'label':'Español',
        'noActivity':'Sin actividad.',
        'priority':'Cambió la prioridad de las tareas',
    },
    'fr':{
        'label':'Français',
        'noActivity':'Aucune activité.',
        'priority':'La priorité des tâches a changé',
    },
    'de':{
        'label':'Deutsch',
        'noActivity':'Keine Aktivität.',
        'priority':'Aufgabenpriorität geändert',
    },
    'ru':{
        'label':'Русский',
        'noActivity':'Нет активности.',
        'priority':'Приоритет задач изменён',
    },
    'pt':{
        'label':'Português (Brasil)',
        'noActivity':'Sem atividade.',
        'priority':'A prioridade das tarefas mudou',
    },
}


class 策略工具:
    '界面语言、输出语言与任务报告语言说明'
    @staticmethod
    def 界面语言(区域:object)->str:
        '把界面区域标成模型能写的语言。不认识的语言包用英文'
        主段=str(区域).lower().split('-')[0]
        if 主段=='zh':
            return 'zh-CN'
        for 语言 in 输出语言表:
            if 语言==主段:
                return 语言
        return 'en'

    @staticmethod
    def 输出语言(语言:str,界面:str='en')->str:
        'ui 跟随当前界面语言，其余用配置里写死的语言'
        if 语言=='ui':
            return 界面
        return 语言

    @staticmethod
    def 任务语言说明(语言:str,界面:str='en')->str:
        '只约束任务树正文。模型其余工作仍跟用户的语言要求'
        名称=语言文本[策略工具.输出语言(语言,界面)]['label']
        return (
            '仅对时间线任务树的内容，用'+名称+'书写标题、说明、'
            '进度笔记、结果和讨论回复。'
            '其余工作和对话遵循用户的语言要求。'
        )

    @staticmethod
    def 报告语言说明(语言:str,界面:str='en')->str:
        '独立报告查询用的固定语言规则'
        名称=语言文本[策略工具.输出语言(语言,界面)]['label']
        return (
            '所有标题、说明和面向用户的文本都必须用'
            +名称+'书写。'
        )

    @staticmethod
    def 对齐分钟(时刻:int)->int:
        '把墙钟毫秒对齐到这一分钟的起点。报告不在秒以下工作'
        return (时刻//分钟毫秒)*分钟毫秒
