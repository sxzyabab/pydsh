'重放会话里的日程变更，得到还有效的提醒，并拼成要发给模型的文本'
import json
from dataclasses import dataclass,replace
from datetime import datetime,timedelta,timezone
from ...基础设施.通用工具 import (
    是否有限数,
    是否正有限数,
    是否正安全整数,
    是否非负安全整数,
)
from ...工具.时间 import 毫秒转Z结尾文本
from .异常 import 日程日志错误

变更版本:int=1
最短固定间隔秒:int=60
标题上限:int=120
纪元起点:datetime=datetime(1970,1,1,tzinfo=timezone.utc)
四位年下界毫秒:int=-62135596800000
四位年上界毫秒:int=253402300799999
标准时间格式:str='%Y-%m-%dT%H:%M:%S.%fZ'
提醒字段={
    'after':(
        ('id','kind','prompt','afterSeconds','scheduledAt'),
        'after 日程必须恰好包含 id、kind、prompt、afterSeconds 和 scheduledAt。',
        'after 的 prompt 必须非空且已裁切。',
    ),
    'at':(
        ('id','kind','prompt','scheduledAt'),
        'at 日程必须恰好包含 id、kind、prompt 和 scheduledAt。',
        'at 的 prompt 必须非空且已裁切。',
    ),
    'every':(
        ('id','kind','prompt','everySeconds','scheduledAt'),
        'every 日程必须恰好包含 id、kind、prompt、everySeconds 和 scheduledAt。',
        'every 的 prompt 必须非空且已裁切。',
    ),
}

@dataclass
class 提醒记录:
    '一条还有效的提醒。写出日志时可选字段缺席就不写键'
    标识:str
    种类:str
    正文:str
    预定时刻:str
    延迟秒:int=None
    间隔秒:int=None
    标题:str=None

@dataclass
class 创建变更:
    '一次创建。日程是本包记录，不是日志字典'
    日程:提醒记录

@dataclass
class 删除变更:
    '一次删除'
    标识:str

@dataclass
class 派发变更:
    '一次派发。接受时刻只在固定间隔时有'
    标识:str
    接受时刻:str=None

    def 组字典(自身):
        '追加进会话的 schedule/change 载荷'
        结果={'version':变更版本,'operation':'dispatch','id':自身.标识}
        if 自身.接受时刻 is not None:
            结果['acceptedAt']=自身.接受时刻
        return 结果

@dataclass
class 出现时刻:
    '固定间隔这一跳的出现时间。下次为空表示推不出去'
    这次:str
    下次:str=None

@dataclass
class 固定频率一条:
    '固定间隔这一批里的一条：还有效的提醒，以及这次该响的时刻'
    记录:提醒记录
    这次时刻:str

def 读出时刻(文字:object)->datetime|None:
    '用 datetime 按固定格式读取。轮廓不对或不是真实日历时返回 None'
    if not isinstance(文字,str):
        return None
    try:
        return datetime.strptime(文字,标准时间格式).replace(tzinfo=timezone.utc)
    except ValueError:
        return None

def 时间文字换成毫秒(文字:object)->int|None:
    '只接受来回转换后仍是三位小数、以 Z 结尾的时间'
    时刻=读出时刻(文字)
    if 时刻 is None:
        return None
    毫秒=(时刻-纪元起点)//timedelta(milliseconds=1)
    if 毫秒转Z结尾文本(毫秒)!=文字:
        return None
    return 毫秒

def 读出标准时间(文字:object)->str:
    '日志里的时间必须是真实日历，并且来回转换后一字不差'
    if 读出时刻(文字) is None:
        if isinstance(文字,str) and len(文字)==24 and 文字[10]=='T' and 文字.endswith('Z'):
            raise 日程日志错误('scheduledAt 不是真实的 UTC 日历瞬间。')
        raise 日程日志错误('scheduledAt 必须是四位年份的规范 RFC 3339 UTC 瞬间。')
    if 时间文字换成毫秒(文字) is None:
        raise 日程日志错误('scheduledAt 必须是四位年份的规范 RFC 3339 UTC 瞬间。')
    return 文字

def 读出编号(文字:object)->str:
    '编号是去掉两端空白后仍然非空的字符串'
    if (not isinstance(文字,str)) or len(文字)==0 or 文字.strip()!=文字:
        raise 日程日志错误('日程 id 必须是非空字符串，且两端不能有空白。')
    return 文字

def 读出标题(文字:object)->str:
    '旧记录可以没有标题。有了就必须已去掉两端空白，并且不超过上限'
    if not isinstance(文字,str) or len(文字.strip())==0:
        raise 日程日志错误('标题裁切后不能为空。')
    if len(文字)>标题上限:
        raise 日程日志错误(f'标题至多 {标题上限} 个字符。')
    if 文字.strip()!=文字:
        raise 日程日志错误('标题必须已裁掉两端空白。')
    return 文字

def 读出一条提醒(提醒载荷:object)->提醒记录:
    '按 after、at、every 读出一条提醒。标题可以缺'
    #kind 必须是 v1 的 after、at、every，键集只能多一个 title
    if not isinstance(提醒载荷,dict):
        raise 日程日志错误('日程记录必须是字典。')
    种类=提醒载荷.get('kind')
    规格=提醒字段.get(种类)
    if 规格 is None:
        raise 日程日志错误('v1 日程的 kind 必须是 after、at 或 every。')
    必须,键集消息,正文消息=规格
    实际=set(提醒载荷)
    if not set(必须)<=实际<=set(必须)|{'title'}:
        raise 日程日志错误(键集消息)
    正文=提醒载荷.get('prompt')
    if (not isinstance(正文,str)) or len(正文)==0 or 正文.strip()!=正文:
        raise 日程日志错误(正文消息)
    if 种类=='after' and not 是否正安全整数(提醒载荷.get('afterSeconds')):
        raise 日程日志错误('afterSeconds 必须是正的安全整数。')
    if 种类=='every' and (
        (not 是否正安全整数(提醒载荷.get('everySeconds')))
        or 提醒载荷['everySeconds']<最短固定间隔秒
    ):
        raise 日程日志错误(f'everySeconds 必须是不小于 {最短固定间隔秒} 的安全整数。')

    #正文和间隔判完再拼记录；标题可以缺
    延迟秒=None
    间隔秒=None
    标题=None
    if 种类=='after':
        延迟秒=int(提醒载荷['afterSeconds'])
    if 种类=='every':
        间隔秒=int(提醒载荷['everySeconds'])
    if 'title' in 提醒载荷 and 提醒载荷['title'] is not None:
        标题=读出标题(提醒载荷['title'])
    return 提醒记录(
        读出编号(提醒载荷['id']),种类,正文,
        读出标准时间(提醒载荷['scheduledAt']),延迟秒,间隔秒,标题,
    )

def 读出一条变更(变更载荷:object)->创建变更 |删除变更 |派发变更:
    '读出创建、删除或发送记录'
    if not isinstance(变更载荷,dict):
        raise 日程日志错误('schedule/change 载荷必须是字典。')
    if 变更载荷.get('version')!=变更版本:
        raise 日程日志错误('schedule/change 的 version 必须是 1。')
    操作=变更载荷.get('operation')
    字段=set(变更载荷)
    if 操作=='create' and 字段=={'version','operation','schedule'}:
        return 创建变更(读出一条提醒(变更载荷['schedule']))
    if 操作=='delete' and 字段=={'version','operation','id'}:
        return 删除变更(读出编号(变更载荷['id']))
    if 操作=='dispatch' and 字段=={'version','operation','id'}:
        return 派发变更(读出编号(变更载荷['id']))
    if 操作=='dispatch' and 字段=={'version','operation','id','acceptedAt'}:
        return 派发变更(读出编号(变更载荷['id']),读出标准时间(变更载荷['acceptedAt']))
    if 操作=='dispatch':
        raise 日程日志错误('派发变更只能包含 id，以及可选的 acceptedAt。')
    if 操作=='create':
        raise 日程日志错误('创建变更必须恰好包含 version、operation 和 schedule。')
    if 操作=='delete':
        raise 日程日志错误('删除变更必须恰好包含 version、operation 和 id。')
    raise 日程日志错误('schedule/change 的 operation 必须是 create、delete 或 dispatch。')

def 算出这次该响的时刻(记录:提醒记录,接受于:int|None)->出现时刻:
    '按固定间隔直接跳到最近一次该响的时间，不把错过的次数逐个列出来'
    目标=时间文字换成毫秒(记录.预定时刻)
    if 目标 is None:
        raise 日程日志错误('every 的 scheduledAt 必须是可表示的四位年份瞬间。')
    间隔=记录.间隔秒*1000
    if (not 是否有限数(接受于)) or 接受于<四位年下界毫秒 or 接受于>四位年上界毫秒:
        raise 日程日志错误('every 的 acceptedAt 必须是可表示的四位年份瞬间。')
    if not 是否正有限数(间隔):
        raise 日程日志错误('every 的间隔毫秒必须是正的安全整数。')
    if 接受于<目标:
        raise 日程日志错误('every 派发不能早于当前的 scheduledAt。')
    步数=(接受于-目标)//间隔
    出现=目标+步数*间隔
    if 出现<目标 or 出现>接受于:
        raise 日程日志错误('every 的出现算术必须落在已接受的区间内。')
    这次=毫秒转Z结尾文本(出现)
    下次=出现+间隔
    if 下次>四位年上界毫秒:
        return 出现时刻(这次)
    return 出现时刻(这次,毫秒转Z结尾文本(下次))

def 发送之后还留下的记录(记录:提醒记录,变更:派发变更)->提醒记录|None:
    '一次性发送后就没有了。固定间隔则把目标推到下一次，推不出来也没有了'
    带着决定时刻=变更.接受时刻 is not None
    if 记录.种类!='every':
        if 带着决定时刻:
            raise 日程日志错误('一次性派发不能包含 acceptedAt。')
        return None
    if not 带着决定时刻:
        raise 日程日志错误('every 派发必须包含 acceptedAt。')
    出现=算出这次该响的时刻(记录,时间文字换成毫秒(变更.接受时刻))
    if 出现.下次 is None:
        return None
    return replace(记录,预定时刻=出现.下次)

def 重放成还有效的提醒(事件列表:list,继承事件数:int=0)->list:
    '按顺序重放日程变更。返回现在还有效的提醒，创建顺序保留'
    #继承前缀不能超出这份日志
    if (not 是否非负安全整数(继承事件数)) or 继承事件数>len(事件列表):
        raise 日程日志错误('继承事件数必须落在所给事件日志之内。')

    #按创建、删除、派发重放，返回值保持创建顺序
    活动={}
    用过=set()
    for 事件 in 事件列表[int(继承事件数):]:
        if not isinstance(事件,dict) or 'type' not in 事件 or 事件['type']!='schedule/change':
            continue
        变更=读出一条变更(事件['data'] if 'data' in 事件 else None)
        if isinstance(变更,创建变更):
            标识=变更.日程.标识
            if 标识 in 用过:
                raise 日程日志错误(f'日程 id {标识} 被复用。')
            用过.add(标识)
            活动[标识]=变更.日程
        elif isinstance(变更,删除变更):
            if 变更.标识 not in 活动:
                raise 日程日志错误(f'删除指向了不活动的 id {变更.标识}')
            del 活动[变更.标识]
        elif isinstance(变更,派发变更):
            if 变更.标识 not in 活动:
                raise 日程日志错误(f'派发指向了不活动的 id {变更.标识}')
            记录=活动[变更.标识]
            下一=发送之后还留下的记录(记录,变更)
            if 下一 is None:
                del 活动[变更.标识]
            else:
                活动[变更.标识]=下一
        else:
            raise 日程日志错误('无法识别的日程变更 '+str(变更))
    return list(活动.values())

def 日程视图(记录:dict,现在:int)->dict:
    '给调用方看的副本：加上是否已过点，投递方式固定为主机'
    视图=dict(记录)
    时刻=时间文字换成毫秒(记录['scheduledAt'])
    视图['state']='overdue' if 时刻 is not None and 现在>=时刻 else 'scheduled'
    视图['deliveryMode']='host'
    return 视图

def 拼成提醒文本(记录:提醒记录)->str:
    '一条到期提醒。编号和正文用 JSON 转义，避免正文打断固定格式'
    return '\n'.join([
        '[SCHEDULE REMINDER]',
        '这是来自用户的定时消息',
        'schedule_id_json: '+json.dumps(记录.标识,ensure_ascii=False),
        'occurrence_at: '+记录.预定时刻,
        'reminder_prompt_json: '+json.dumps(记录.正文,ensure_ascii=False),
    ])

def 拼成固定频率提醒文本(提醒列表:list)->str:
    '一批固定间隔提醒，合成一条文本'
    载荷=[]
    for 提醒项 in 提醒列表:
        记录=提醒项.记录
        载荷.append({
            'schedule_id':记录.标识,
            'occurrence_at':提醒项.这次时刻,
            'reminder_prompt':记录.正文,
        })
    return '\n'.join([
        '[SCHEDULE REMINDER BATCH]',
        '这是来自用户的定时消息',
        'reminders_json: '+json.dumps(载荷,ensure_ascii=False),
    ])
