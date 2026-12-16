'控制类工具的结果卡。实体列表、操作回执与位置列表都从这里读'
import re
from dataclasses import replace as 替换
from .工具块 import 是记录
from .详情形状 import (
    详情卡,详情字段,详情徽章,详情分组,详情位置,详情项,代码段,
    空态详情,检视条目,计算徽章,
)

__all__=['控制详情']

输出截断='\n[output truncated]'
智能体行=re.compile(r'^(\S+) \[([^\]]+)\](?: parent=(\S+) depth=([0-9]+))?(?: — (.*))?$')
后台行=re.compile(r'^(\S+) \[([^\]]+)\] (\S+) — (.*)$')
终端行=re.compile(r'^(\S+)(?: \((.*?)\))? \[([^\]]+)\] (running|exited code=(\S+) signal=(\S+))(?: pid=([0-9]+))?$')
位置行=re.compile(r'^(.*):([0-9]+):([0-9]+)$')
网址形=re.compile(r'^[a-z][a-z0-9+.-]*:',re.IGNORECASE)
盘符形=re.compile(r'^[a-z]:[\\/]',re.IGNORECASE)
子智能体启动=re.compile(r'^started (background subagent job|subagent) (\S+)$')
后台状态=re.compile(r'\n\[status: ([^,\]\n]+)(?:, ([^\]\n]+))?\]$')
终端打开=re.compile(r'^started terminal session (\S+)(?: \((.*?)\))? \[type: ([^\]]+)\]\n([\s\S]*)$')
终端读取=re.compile(r'\n\[lines: ([0-9]+)-([0-9]+) of ([0-9]+)\](\n\[output truncated\])?$')
终端信号=re.compile(r'^delivered (\S+) to foreground process group ([0-9]+)$')

目标键=('target','agent_id','sessionId','job_id')
子智能体启动种类='subagent'
无子智能体='(no subagents)'
无后台任务='(no background jobs)'
无终端='(no terminal sessions)'
无位置='No results.'
位置省略前缀='… '
子智能体回复标题='智能体回复'
任务内容标签='任务内容'
没有运行的子智能体='没有正在运行的子智能体'


def _参数串(参数,键):
    '取字符串参数。没有则空串'
    值=参数.get(键)
    return 值 if type(值) is str else ''


def _目标名(参数):
    '这次调用操作的对象名。四个键里第一个有值的'
    for 键 in 目标键:
        值=_参数串(参数,键)
        if 值!='':
            return 值
    return ''


def _回执(标题,徽章,字段列=(),说明=None):
    '带展开摘要的回执。展开后行摘要换成标题本身'
    条目=详情项(标题=标题,徽章=徽章,字段列=tuple(字段列),描述=说明)
    return 详情卡(条目列=(条目,),摘要=标题+' · '+徽章.标签,展开摘要=标题)


def _智能体列表(文本,JSON值):
    'list_agents 的文本或 JSON'
    if type(JSON值) is list:
        return 空态详情(检视条目(JSON值),str(len(JSON值))+' 个智能体')
    if 文本==无子智能体:
        return 空态详情((),'0 个智能体')
    条目列=[]
    for 行 in 文本.split('\n'):
        匹配=智能体行.search(行)
        if 匹配 is None:
            return None
        标识,状态,父级,深度,标题=匹配.group(1),匹配.group(2),匹配.group(3),匹配.group(4),匹配.group(5)
        字段列=()
        if 父级 is not None:
            字段列=(
                详情字段(标签='父级',值文本=父级),
                详情字段(标签='层级',值文本='' if 深度 is None else 深度),
            )
        条目列.append(详情项(
            标题=标识 if 标题 is None else 标题,
            副标题=标识 if 标题 is not None else None,
            徽章=计算徽章(状态),
            字段列=字段列,
        ))
    return 空态详情(条目列,str(len(条目列))+' 个智能体')


def _后台列表(文本):
    'job_list 文本'
    if 文本==无后台任务:
        return 空态详情((),'0 个后台任务')
    条目列=[]
    for 行 in 文本.split('\n'):
        匹配=后台行.search(行)
        if 匹配 is None:
            return None
        标识,种类,状态,标题=匹配.group(1),匹配.group(2),匹配.group(3),匹配.group(4)
        条目列.append(详情项(
            标题=标题,
            副标题=标识,
            徽章=计算徽章(状态),
            字段列=(详情字段(标签='类型',值文本=种类),),
        ))
    return 空态详情(条目列,str(len(条目列))+' 个后台任务')


def _终端列表(文本):
    'terminal_list 文本'
    if 文本==无终端:
        return 空态详情((),'0 个终端')
    条目列=[]
    for 行 in 文本.split('\n'):
        匹配=终端行.search(行)
        if 匹配 is None:
            return None
        标识,名称,类型,状态=匹配.group(1),匹配.group(2),匹配.group(3),匹配.group(4)
        退出码,信号,进程=匹配.group(5),匹配.group(6),匹配.group(7)
        字段列=[详情字段(标签='类型',值文本=类型)]
        if 进程 is not None:
            字段列.append(详情字段(标签='进程 ID',值文本=进程))
        if 退出码 is not None:
            字段列.append(详情字段(标签='退出码',值文本=退出码))
        if 信号 is not None and 信号!='null':
            字段列.append(详情字段(标签='信号',值文本=信号))
        if 状态=='running':
            徽章=计算徽章('running')
        else:
            徽章=详情徽章(标签='已退出',色调='success' if 退出码=='0' else 'neutral')
        条目列.append(详情项(
            标题=标识 if 名称 is None else 名称,
            副标题=标识 if 名称 is not None else None,
            徽章=徽章,
            字段列=tuple(字段列),
        ))
    return 空态详情(条目列,str(len(条目列))+' 个终端')


def _语言服务详情(参数,文本):
    'lsp 的悬停或位置列表'
    文件=_参数串(参数,'file_path')
    操作=_参数串(参数,'operation')
    行号=参数.get('line')
    列号=参数.get('character')
    if 文件=='' or type(行号) is not int or type(列号) is not int:
        return None
    来源=文件+':'+str(行号)+':'+str(列号)
    # 悬停把全文当正文；位置列表逐行拆，省略行只留说明
    if 操作=='hover':
        return 空态详情((详情项(
            标题=来源,
            位置=详情位置(路径=文件,行号=行号),
            正文=文本,
        ),),来源)
    if 文本==无位置:
        return 空态详情((),'0 个位置')
    条目列=[]
    for 行 in 文本.split('\n'):
        if 行.startswith(位置省略前缀):
            条目列.append(详情项(描述=行))
            continue
        匹配=位置行.search(行)
        if 匹配 is None:
            return None
        路径,命中行,命中列=匹配.group(1),匹配.group(2),匹配.group(3)
        是网址=网址形.search(路径) is not None and 盘符形.search(路径) is None
        位置=None if 是网址 else 详情位置(路径=路径,行号=int(命中行))
        条目列.append(详情项(
            标题=路径,
            副标题='第 '+命中行+' 行，第 '+命中列+' 列',
            位置=位置,
        ))
    # 带标题的行才算命中，省略说明不计入
    命中数=0
    for 条目 in 条目列:
        if 条目.标题 is not None:
            命中数=命中数+1
    return 空态详情(条目列,文件+' · '+str(命中数)+' 个位置')


def 控制详情(名称,参数,文本,JSON值):
    '从已记录输出派生实体列表与操作回执。不认识的名字给 None'
    目标=_目标名(参数)
    # 名单：智能体、后台任务、终端，以及语言服务位置
    if 名称=='list_agents':
        return _智能体列表(文本,JSON值)
    if 名称=='job_list':
        return _后台列表(文本)
    if 名称=='terminal_list':
        return _终端列表(文本)
    if 名称=='lsp':
        return _语言服务详情(参数,文本)

    # 队友和团队任务直接检视记录，翻页时补下一页位置
    if 名称=='spawn_teammate':
        if not 是记录(JSON值) or not 是记录(JSON值.get('member')):
            return None
        return 空态详情(检视条目(JSON值['member']),_参数串(参数,'name'))
    if 名称=='team_task_create' or 名称=='team_task_get' or 名称=='team_task_update':
        if not 是记录(JSON值) or type(JSON值.get('subject')) is not str:
            return None
        return 空态详情(检视条目(JSON值),JSON值['subject'])
    if 名称=='team_task_list':
        if not 是记录(JSON值) or type(JSON值.get('tasks')) is not list:
            return None
        游标=JSON值.get('nextCursor')
        if 'nextCursor' in JSON值 and type(游标) is not int:
            return None
        卡=空态详情(检视条目(JSON值['tasks']),str(len(JSON值['tasks']))+' 个团队任务')
        if 'nextCursor' in JSON值:
            卡=替换(卡,说明='后面还有任务；下一页位置为 '+str(游标))
        return 卡

    # 发消息、中断、等待，都是对一个目标的回执
    if 名称=='send_message':
        状态=JSON值.get('status') if 是记录(JSON值) else None
        if 状态=='accepted':
            return _回执(目标,详情徽章(标签='消息已送达',色调='success'),(),_参数串(参数,'message'))
        if 状态=='queued':
            return _回执(目标,详情徽章(标签='已入队',色调='warning'),(),_参数串(参数,'message'))
        if 文本=='message delivered to agent '+目标:
            return _回执(目标,详情徽章(标签='消息已送达',色调='success'),(),_参数串(参数,'message'))
        return None
    if 名称=='interrupt_agent':
        if 是记录(JSON值) and type(JSON值.get('previousStatus')) is str:
            return _回执(目标,详情徽章(标签='已请求中断',色调='warning'),(
                详情字段(标签='中断前状态',值文本=计算徽章(JSON值['previousStatus']).标签),
            ))
        if 文本=='interrupt requested for agent '+目标:
            return _回执(目标,详情徽章(标签='已请求中断',色调='warning'))
        return None
    if 名称=='wait_agent':
        if not 是记录(JSON值) or type(JSON值.get('timedOut')) is not bool:
            return None
        无进展=JSON值.get('noProgress')
        if 是记录(无进展) and type(无进展.get('message')) is str:
            return 空态详情((详情项(
                标题=没有运行的子智能体,
                描述=无进展['message'],
            ),),没有运行的子智能体)
        标签='等待超时' if JSON值['timedOut'] else '检测到变化'
        return _回执('子智能体状态',详情徽章(标签=标签))

    # 刚启动给回执；已经跑完就把回复和任务内容摊开
    if 名称=='subagent':
        启动=子智能体启动.search(文本)
        if 启动 is not None:
            字段名='智能体 ID' if 启动.group(1)==子智能体启动种类 else '任务 ID'
            return _回执(_参数串(参数,'prompt'),详情徽章(标签='已启动',色调='info'),(
                详情字段(标签=字段名,值文本='' if 启动.group(2) is None else 启动.group(2)),
            ))
        return 空态详情((详情项(
            标题=子智能体回复标题,
            正文=文本,
            分组列=(详情分组(标签=任务内容标签,条目列=(
                详情项(描述=_参数串(参数,'prompt')),)),),
        ),),子智能体回复标题)
    if 名称=='list_subagent_models':
        条目列=[]
        for 行 in 文本.split('\n'):
            切开=行.find(' — ')
            if 切开<0:
                条目列.append(详情项(描述=行))
            else:
                条目列.append(详情项(标题=行[:切开],描述=行[切开+3:]))
        摘要=_参数串(参数,'model') or _参数串(参数,'provider') or '可用模型'
        return 空态详情(条目列,摘要)

    # 后台输出拆掉状态尾；取消只认两句固定回执
    if 名称=='job_output':
        匹配=后台状态.search(文本)
        if 匹配 is None or 匹配.group(1) is None:
            return None
        输出=文本[:匹配.start()]
        截断=输出.endswith(输出截断)
        代码=输出[:-len(输出截断)] if 截断 else 输出
        说明段=[]
        if 匹配.group(2) is not None:
            说明段.append(匹配.group(2))
        if 截断:
            说明段.append('输出已截断')
        徽章=计算徽章(匹配.group(1))
        条目=详情项(
            标题=目标,
            徽章=徽章,
            代码=代码段(文本=代码),
            描述=' · '.join(说明段) if len(说明段)>0 else None,
        )
        return 详情卡(条目列=(条目,),摘要=目标+' · '+徽章.标签,展开摘要=目标)
    if 名称=='job_kill':
        if 文本=='requested cancellation of job '+目标:
            return _回执(目标,详情徽章(标签='已请求取消',色调='warning'),(),_参数串(参数,'reason'))
        if 文本.startswith('job '+目标+' had already finished '):
            return _回执(目标,详情徽章(标签='任务已结束',色调='neutral'))
        return None

    # 打开、读一段、发信号、关闭
    if 名称=='terminal_open':
        匹配=终端打开.search(文本)
        if 匹配 is None or 匹配.group(1) is None or 匹配.group(3) is None or 匹配.group(4) is None:
            return None
        标题=匹配.group(1) if 匹配.group(2) is None else 匹配.group(2)
        条目=详情项(
            标题=标题,
            副标题=匹配.group(1) if 匹配.group(2) is not None else None,
            徽章=详情徽章(标签='已启动',色调='info'),
            字段列=(详情字段(标签='类型',值文本=匹配.group(3)),),
            代码=代码段(文本=匹配.group(4)),
        )
        return 空态详情((条目,),标题)
    if 名称=='terminal_read':
        匹配=终端读取.search(文本)
        if 匹配 is None:
            return None
        起行='' if 匹配.group(1) is None else 匹配.group(1)
        止行='' if 匹配.group(2) is None else 匹配.group(2)
        共='' if 匹配.group(3) is None else 匹配.group(3)
        条目=详情项(
            标题=目标,
            副标题='第 '+起行+'–'+止行+' 行，共 '+共+' 行',
            代码=代码段(文本=文本[:匹配.start()]),
            描述='输出已截断' if 匹配.group(4) is not None else None,
        )
        return 空态详情((条目,),目标)
    if 名称=='terminal_signal':
        匹配=终端信号.search(文本)
        if 匹配 is None or 匹配.group(1) is None or 匹配.group(2) is None:
            return None
        return _回执(目标,详情徽章(标签='信号已发送',色调='success'),(
            详情字段(标签='信号',值文本=匹配.group(1)),
            详情字段(标签='进程组',值文本=匹配.group(2)),
        ))
    if 名称=='terminal_close':
        if 文本=='closed terminal session '+目标:
            return _回执(目标,详情徽章(标签='已关闭'))
        if 文本=='terminal session '+目标+' was already closing':
            return _回执(目标,详情徽章(标签='关闭中'))
        return None
    return None
