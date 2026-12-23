'会话命令的应答文案：每条应答都走这一张表，运营方用 locale 切语言'
from __future__ import annotations
__all__=['文案表','取文案','填数量','描述时长','内置命令顺序']

内置命令顺序=('stop','clear','new','status','help')

中文={
    'stopped':'已停止 {count} 个会话。',
    'nothingToStop':'没有正在运行的会话。',
    'reset':'已重置 {count} 个会话，下一轮对话将使用新的上下文。',
    'nothingToReset':'没有可重置的会话。',
    'noSession':'当前聊天还没有会话。',
    'denied':'你没有权限执行这个命令。',
    'done':'已完成。',
    'interrupted':'该命令此前已开始执行，但结果未能落盘（结果未知，未重复执行）。',
    'helpTitle':'可用命令：',
    'colon':'：',
    'describe':{
        'stop':'停止正在运行的会话',
        'clear':'清空会话（重置上下文）',
        'new':'开启新会话（重置上下文）',
        'status':'查看会话状态',
        'help':'显示这个帮助',
    },
    'status':{
        'session':'会话',
        'model':'模型',
        'state':'状态',
        'queued':'排队消息',
        'activity':'最近活动',
        'running':'运行中',
        'idle':'空闲',
    },
    'age':{'seconds':'{count} 秒前','minutes':'{count} 分钟前','hours':'{count} 小时前'},
}

英文={
    'stopped':'Stopped {count} session(s).',
    'nothingToStop':'No session is running.',
    'reset':'Reset {count} session(s); the next turn starts from a fresh context.',
    'nothingToReset':'No session to reset.',
    'noSession':'This chat has no session yet.',
    'denied':'You are not allowed to run this command.',
    'done':'Done.',
    'interrupted':'This command was already started before its result could be recorded (outcome unknown; not re-run).',
    'helpTitle':'Commands:',
    'colon':': ',
    'describe':{
        'stop':'Stop the running session',
        'clear':'Clear the session (reset context)',
        'new':'Start a new session (reset context)',
        'status':'Show the session status',
        'help':'Show this help',
    },
    'status':{
        'session':'Session',
        'model':'Model',
        'state':'State',
        'queued':'Queued',
        'activity':'Last active',
        'running':'running',
        'idle':'idle',
    },
    'age':{'seconds':'{count}s ago','minutes':'{count}m ago','hours':'{count}h ago'},
}

文案表={'zh':中文,'en':英文}


def 取文案(locale:str)->dict:
    '某一种语言的应答文案表'
    return 文案表[locale]


def 填数量(模板:str,数量:int)->str:
    '把模板里的 {count} 换成数字'
    return 模板.replace('{count}',str(数量))


def 描述时长(毫秒:int|float,文案:dict)->str:
    '一次会话上次活动距今多久：秒、分或小时，取读起来最顺的单位'
    秒=max(0,int(毫秒//1000))
    if 秒<60:
        return 填数量(文案['age']['seconds'],秒)
    分=秒//60
    if 分<60:
        return 填数量(文案['age']['minutes'],分)
    return 填数量(文案['age']['hours'],分//60)
