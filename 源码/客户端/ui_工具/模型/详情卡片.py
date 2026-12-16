'详情卡的总入口。控制类、检视类、目标与日程都在这里汇总'
import re
from dataclasses import replace as 替换
from ....工具 import 时间
from .工具块 import 解析工具调用,单结果文本,解析JSON,是记录
from .详情形状 import (
    详情卡,详情字段,详情项,详情状态,非空文本,
)
from .详情控制 import 控制详情
from .详情检视 import 检视详情

__all__=['待办状态','待办详情','目标详情','解析详情卡片']

待办状态={
    'completed':'已完成',
    'in_progress':'进行中',
    'pending':'待处理',
}
目标阶段={
    'active':'进行中',
    'paused':'已暂停',
    'blocked':'受阻',
    'complete':'已完成',
}
星期字='一二三四五六日'
零秒=re.compile(r':00\.000$')
零毫秒=re.compile(r'\.000$')
安全整数上限=9007199254740991
等待继续='等待继续'
空清单='任务清单为空'
无目标='没有目标'
已删除='已删除'
单次='单次'
日程状态={'scheduled':'等待触发','overdue':'已到期，等待会话恢复'}


def _非负整数(值):
    '非负安全整数'
    return type(值) is int and 0<=值<=安全整数上限


def _格式化日期(时刻文本,回退=None):
    '把 ISO 文本格式化成当地日期时间。认不出则原文或回退'
    毫秒=时间.解析瞬间(时刻文本)
    if 毫秒 is None:
        return 时刻文本 if 回退 is None else 回退
    try:
        return 时间.年月日时分秒文本(毫秒)
    except (OverflowError,OSError,ValueError):
        return 时刻文本 if 回退 is None else 回退


def 待办详情(参数):
    '从 todo_write 参数派生紧凑待办列表。字段非法则 None'
    if type(参数.get('todos')) is not list:
        return None
    条目列=[]
    已见=set()
    for 待办 in 参数['todos']:
        if not 是记录(待办) or not 非空文本(待办.get('content')):
            return None
        状态=待办.get('status')
        if 状态 not in 待办状态:
            return None
        标题=待办['content'].strip()
        if 标题 in 已见:
            return None
        已见.add(标题)
        条目列.append(详情项(
            标题=标题,
            状态=详情状态(状态值=状态,标签=待办状态[状态]),
        ))
    return 详情卡(条目列=tuple(条目列),空态=空清单)


def 目标详情(值):
    'create、get、update_goal 的结果'
    if not 是记录(值):
        return None
    if 值.get('goal') is None:
        return 详情卡(条目列=(),空态=无目标)
    目标=值['goal']
    if not 是记录(目标) or not 非空文本(目标.get('id')):
        return None
    if not 非空文本(目标.get('objective')):
        return None
    轮次=目标.get('roundsStarted')
    上限=目标.get('maxGoalRounds')
    if not _非负整数(目标.get('revision')) or not _非负整数(轮次):
        return None
    if not _非负整数(上限):
        return None
    阶段=目标.get('phase')
    if 阶段 not in 目标阶段:
        return None
    激活=值.get('activation')
    if 激活!='armed' and 激活!='disarmed':
        return None
    # 阶段和激活合成状态文，受阻原因要有代号和说明才附上
    阶段文=等待继续 if 阶段=='active' and 激活=='disarmed' else 目标阶段[阶段]
    字段列=[
        详情字段(标签='状态',值文本=阶段文),
        详情字段(标签='执行轮次',值文本=str(轮次)+' / '+str(上限)),
    ]
    if 'blockedReason' in 目标:
        原因=目标['blockedReason']
        if not 是记录(原因) or not 非空文本(原因.get('code')):
            return None
        if not 非空文本(原因.get('message')):
            return None
        字段列.append(详情字段(标签='受阻原因',值文本=原因['message']))
    return 详情卡(条目列=(详情项(标题=目标['objective'],字段列=tuple(字段列)),))


def _间隔文字(秒):
    '把秒数收成日、时、分、秒'
    if 秒%86400==0:
        return str(秒//86400)+' 天'
    if 秒%3600==0:
        return str(秒//3600)+' 小时'
    if 秒%60==0:
        return str(秒//60)+' 分钟'
    return str(秒)+' 秒'


def _短时间(时间):
    '去掉零秒与零毫秒'
    return 零毫秒.sub('',零秒.sub('',时间))


def _星期文本(日列表):
    '1 到 7。空或越界则 None'
    if type(日列表) is not list or len(日列表)==0:
        return None
    标签=[]
    for 日 in 日列表:
        if type(日) is not int or 日<1 or 日>7:
            return None
        标签.append('周'+星期字[日-1])
    return '、'.join(标签)


def _频率文字(值,种类):
    '重复规则摊成一句。畸形则 None'
    if 种类=='at':
        return 单次
    if 种类=='after':
        秒=值.get('afterSeconds')
        if not _非负整数(秒) or 秒==0:
            return None
        return 单次
    if 种类=='every':
        秒=值.get('everySeconds')
        if not _非负整数(秒) or 秒==0:
            return None
        return '每 '+_间隔文字(秒)
    if 种类=='daily':
        if not 非空文本(值.get('time')) or not 非空文本(值.get('timeZone')):
            return None
        return '每天 '+_短时间(值['time'])+'（'+值['timeZone']+'）'
    if 种类=='weekly':
        日文=_星期文本(值.get('weekdays'))
        if not 非空文本(值.get('time')) or not 非空文本(值.get('timeZone')):
            return None
        if 日文 is None:
            return None
        return '每周 '+日文+' '+_短时间(值['time'])+'（'+值['timeZone']+'）'
    if 种类=='cron':
        if not 非空文本(值.get('expression')) or not 非空文本(值.get('timeZone')):
            return None
        return 'Cron '+值['expression']+'（'+值['timeZone']+'）'
    return None


def _日程条目(值):
    '一条日程。时刻必须是报文里的 ISO 毫秒 Z'
    if not 是记录(值) or not 非空文本(值.get('id')) or not 非空文本(值.get('prompt')):
        return None
    时刻=值.get('scheduledAt')
    if type(时刻) is not str:
        return None
    投递=值.get('deliveryMode')
    if 投递!='host' and 投递!='session-local':
        return None
    状态=值.get('state')
    if 状态 not in 日程状态:
        return None
    if 时间.解析瞬间(时刻) is None:
        return None
    频率=_频率文字(值,值.get('kind'))
    if 频率 is None:
        return None
    标题=值['title'] if 非空文本(值.get('title')) else 值['prompt']
    return 详情项(
        标题=标题,
        字段列=(
            详情字段(标签='计划时间',值文本=_格式化日期(时刻,时刻)),
            详情字段(标签='重复',值文本=频率),
            详情字段(标签='状态',值文本=日程状态[状态]),
        ),
    )


def 解析详情卡片(块):
    '已支持的成功结果。未知或畸形返回 None，行保留通用输出'
    if 'kind' not in 块 or 块.get('isError'):
        return None
    调用=解析工具调用(块)
    if 调用 is None:
        return None
    文本=单结果文本(块)
    if 文本 is None:
        return None
    值=解析JSON(文本)
    # 控制和检视先认领，认下的卡直接交回
    详情=控制详情(调用['name'],调用['args'],文本,值)
    if 详情 is None:
        详情=检视详情(调用['name'],调用['args'],文本,值)
    if 详情 is not None:
        return 详情
    if 值 is None:
        return None
    # 目标与日程不走上面两路，按记录形状各自组卡
    名称=调用['name']
    if 名称=='create_goal' or 名称=='get_goal' or 名称=='update_goal':
        return 目标详情(值)
    if 名称=='schedule_create' or 名称=='schedule_update':
        条目=_日程条目(值)
        return None if 条目 is None else 详情卡(条目列=(条目,))
    if 名称=='schedule_list':
        if type(值) is not list:
            return None
        条目列=[]
        for 项 in 值:
            条目=_日程条目(项)
            if 条目 is None:
                return None
            条目列.append(条目)
        return 详情卡(
            条目列=tuple(条目列),
            摘要=str(len(条目列))+' 个定时任务',
            空态='没有定时任务',
        )
    if 名称=='schedule_delete':
        if not 是记录(值) or not 非空文本(值.get('id')) or not 值.get('deleted'):
            return None
        return 详情卡(条目列=(详情项(
            标题=值['id'],
            字段列=(详情字段(标签='状态',值文本=已删除),),
        ),))
    return None
