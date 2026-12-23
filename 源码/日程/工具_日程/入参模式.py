'定时任务四个工具的作者侧说明、输出模式和错误码'
from __future__ import annotations
from ..日程 import (
    最短固定间隔秒,
    标题上限,
    默认列出上限,
    最大列出上限,
)

管理授权=('仅在用户明确要求时创建或修改定时任务；'
    +'用户此前为正在运行的定时任务明确授予的授权仍然有效。')
创建说明=('创建定时任务。在 rrule 的每个发生时点，prompt 会作为用户的定时消息投递到目标会话。'
    +'结果包含任务 id，以及下一次发生：scheduledAt 为 UTC，scheduledAtLocal 为 rrule 时区的本地时间。'
    +'停机之后只投递最近一次错过的发生。崩溃后投递可能重复。')
列出说明='列出定时任务，包括其他会话创建的任务。活动任务在前，按 scheduledAt 排序。'
查看说明='按 id 查看一条定时任务。'
编辑说明='按 id 更新、暂停、恢复或删除一条定时任务。删除不会撤回已入队的消息。'
标题帮助=(f'用用户的语言写的任务名，最多 {标题上限} 个字符：动作加对象。'
    +'不要写入时机、状态、id 和括号后缀。')
规则帮助=('支持的 RFC 5545 子集：一行 DTSTART、一个换行、再一行 RRULE。'
    +'DTSTART 以 Z 结尾表示 UTC，或带 TZID 使用 IANA 时区；'
    +'固定偏移如 UTC+5 写成 Etc/GMT-5，符号相反。'
    +'DTSTART 必须是存在的本地时间。'
    +'带 TZID 的规则在夏令时变化后仍保持本地钟面时间；'
    +'生成出的不存在的本地时间会被跳过，重复的本地时间只发生一次，取较早的瞬间。'
    +'DTSTART 可以在过去；投递从创建之后的第一次发生开始。'
    +'一次性投递是 RRULE:FREQ=DAILY;COUNT=1。'
    +'不允许 SECONDLY；BYSECOND 只取一个值。'
    +'COUNT 最多 1000；更长的规则用 UNTIL。'
    +'MINUTELY 和 HOURLY 不接受任何 BY 部分，'
    +'所以用 DAILY 或 WEEKLY 加上 BYHOUR 和 BYMINUTE 选择钟面时间。'
    +'BYMONTHDAY 和序数 BYDAY 需要 MONTHLY 或 YEARLY；'
    +'BYYEARDAY 和 BYWEEKNO 需要 YEARLY。'
    +'序数 BYDAY 不能与 BYWEEKNO 组合。'
    +'每个 FREQ 周期在 BYSETPOS 之前最多 10080 个候选，BYSETPOS 最多接受 31 个值。'
    +'UNTIL 是以 Z 结尾的 UTC 瞬间。'
    +'示例："DTSTART;TZID=Asia/Singapore:20260901T080000\\n'
    +'RRULE:FREQ=MONTHLY;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-1"')
指令帮助='每个发生时点投递的指令。'
新指令帮助='每个发生时点投递的新指令。'
活动筛选帮助='true 只保留活动任务；false 只保留已暂停和已结束的任务；省略则全部任务。'
条数帮助=f'页大小从 1 到 {最大列出上限}；默认 {默认列出上限}。'
偏移帮助='要跳过的任务数；默认 0。'
标识帮助='任务 id。'
动作帮助='update 应用给出的字段，至少一项；delete 删除任务。'
编辑规则帮助='新的重复规则，格式与 schedule_create 的 rrule 相同。'
编辑目标帮助=('省略则保留目的地及其创建设置。'
    +'给出 target 会替换它们；new_once 预留另一个会话。'
    +'新目标捕获本会话的工作目录和预设。选项与 schedule_create 相同。')
活动开关帮助=('false 暂停任务；true 仅当其时机还有未来发生时才恢复。'
    +'否则请给出新的 rrule。')
期望修订帮助=('返回过该任务的最近一次结果中的 updatedAt；'
    +'若任务在那次结果之后已改变，结果为 schedule_conflict，且不会做任何更改。')

调用方错误码=['subagent_session','internal_error']
创建错误码=[
    'invalid_prompt','invalid_rule','invalid_time_zone','not_future','frequency_too_high',
    *调用方错误码,
]
列出错误码=['invalid_rule',*调用方错误码]
编辑错误码=['invalid_selector',*创建错误码]
目标选项=['this_session','new_once','new']
补丁字段=('title','prompt','rrule','target','active')

会话创建属性={
    'cwd':{'type':'string'},
    'agentPreset':{'type':'string'},
}
目标模式={'oneOf':[
    {
        'type':'object',
        'additionalProperties':False,
        'properties':{
            'kind':{'type':'string','required':True,'const':'session'},
            'sessionId':{'type':'string','required':True},
        },
    },
    {
        'type':'object',
        'additionalProperties':False,
        'properties':{
            'kind':{'type':'string','required':True,'const':'new_once'},
            'sessionId':{'type':'string','required':True},
            'create':{
                'type':'object',
                'additionalProperties':False,
                'required':True,
                'properties':会话创建属性,
            },
        },
    },
    {
        'type':'object',
        'additionalProperties':False,
        'properties':{
            'kind':{'type':'string','required':True,'const':'new'},
            'create':{
                'type':'object',
                'additionalProperties':False,
                'required':True,
                'properties':会话创建属性,
            },
        },
    },
]}
投递模式={
    'type':'object',
    'additionalProperties':False,
    'properties':{
        'scheduledAt':{'type':'string','required':True},
        'deliveredAt':{'type':'string','required':True},
        'targetSessionId':{'type':'string','required':True},
    },
}
任务公共属性={
    'id':{'type':'string','required':True},
    'title':{'type':'string','required':True},
    'prompt':{'type':'string','required':True},
    'scheduledAt':{'type':'string','required':True},
    'scheduledAtLocal':{'type':'string','required':True},
    'target':{'oneOf':目标模式['oneOf'],'required':True},
    'status':{'type':'string','required':True,'enum':['active','paused','ended']},
    'updatedAt':{'type':'string'},
    'lastDelivery':投递模式,
}

def 任务分支(种类字段:dict)->dict:
    '在公共任务字段上叠一种 kind 的专有字段'
    属性=dict(任务公共属性)
    for 字段名 in 种类字段:
        属性[字段名]=种类字段[字段名]
    return {
        'type':'object',
        'additionalProperties':False,
        'properties':属性,
    }

任务模式={'oneOf':[
    任务分支({
        'kind':{'type':'string','required':True,'const':'rrule'},
        'rrule':{'type':'string','required':True},
    }),
    任务分支({
        'kind':{'type':'string','required':True,'const':'cron'},
        'expression':{'type':'string','required':True},
        'timeZone':{'type':'string','required':True},
    }),
    任务分支({
        'kind':{'type':'string','required':True,'const':'every'},
        'everySeconds':{'type':'integer','required':True},
    }),
    任务分支({
        'kind':{'type':'string','required':True,'const':'after'},
        'afterSeconds':{'type':'integer','required':True},
    }),
    任务分支({
        'kind':{'type':'string','required':True,'const':'at'},
    }),
    任务分支({
        'kind':{'type':'string','required':True,'const':'daily'},
        'time':{'type':'string','required':True},
        'timeZone':{'type':'string','required':True},
    }),
    任务分支({
        'kind':{'type':'string','required':True,'const':'weekly'},
        'time':{'type':'string','required':True},
        'timeZone':{'type':'string','required':True},
        'weekdays':{
            'type':'array',
            'required':True,
            'items':{'type':'integer'},
        },
    }),
]}
列出页模式={
    'type':'object',
    'additionalProperties':False,
    'properties':{
        'items':{'type':'array','required':True,'items':任务模式},
        'shown':{'type':'integer','required':True},
        'total':{'type':'integer','required':True},
        'limit':{'type':'integer','required':True},
        'offset':{'type':'integer','required':True},
    },
}
未找到模式={
    'type':'object',
    'additionalProperties':False,
    'properties':{
        'id':{'type':'string','required':True},
        'code':{'type':'string','required':True,'const':'schedule_not_found'},
    },
}
已删除模式={
    'type':'object',
    'additionalProperties':False,
    'properties':{
        'id':{'type':'string','required':True},
        'deleted':{'type':'boolean','required':True,'const':True},
    },
}
冲突模式={
    'type':'object',
    'additionalProperties':False,
    'properties':{
        'id':{'type':'string','required':True},
        'code':{'type':'string','required':True,'const':'schedule_conflict'},
    },
}

def 错误模式(错误码列表:list)->dict:
    '按该工具声明的错误码构造恰好两字段的错误模式'
    return {
        'type':'object',
        'additionalProperties':False,
        'properties':{
            'code':{'type':'string','required':True,'enum':list(错误码列表)},
            'message':{'type':'string','required':True},
        },
    }

创建输出模式={'oneOf':[任务模式,错误模式(创建错误码)]}
列出输出模式={'oneOf':[列出页模式,错误模式(列出错误码)]}
查看输出模式={'oneOf':[任务模式,未找到模式,错误模式(调用方错误码)]}
编辑输出模式={'oneOf':[
    任务模式,已删除模式,未找到模式,冲突模式,错误模式(编辑错误码),
]}

def 目标帮助(新会话间隔秒:int)->str:
    '写出 target 的选项；新会话间隔高于每条任务的最小间隔时写明最多多久一次'
    if 新会话间隔秒<=最短固定间隔秒:
        间隔说明=''
    elif 新会话间隔秒%60==0:
        间隔说明=f'，最多每 {新会话间隔秒//60} 分钟一次'
    else:
        间隔说明=f'，最多每 {新会话间隔秒} 秒一次'
    return ('this_session 投递到本会话；'
        +'new_once 每次都投递到同一个新会话，并在首次投递时打开；'
        +'new 为每次投递打开一个不同的新会话'+间隔说明+'。'
        +'新会话使用本会话的工作目录和预设。'
        +'使用 this_session 或 new_once 时，一次投递会等到上一次结束，'
        +'其间错过的发生只投递最近一次。'
        +'提醒和对本对话的后续用 this_session；'
        +'独立工作（例如定期报告）以及用户要求新对话时，用 new_once 或 new。')
