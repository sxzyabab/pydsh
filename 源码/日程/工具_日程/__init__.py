'面向模型的 schedule_create、schedule_list、schedule_update 和 schedule_delete，叠在宿主 schedule 服务上'
from ...基础设施.通用工具 import 是否整值数,是否正安全整数,最大安全整数
from ...基础设施.通用工具 import 紧凑json编码
from ...基础设施.通用工具 import 当前毫秒
from ...内核.工具 import 定义工具
from ...子智能体.子智能体 import 委托深度于
from ..日程 import (
    最短固定间隔秒,标题上限,日程视图,
    日程规则非法,日程提示非法,日程时区非法,日程不在未来,日程时间越界,日程子体拒绝,
)

必填标题消息='title 必填，且去除首尾空白后不得为空。'
共有视图属性={
    'id':{'type':'string','required':True},
    'title':{'type':'string','required':True},
    'prompt':{'type':'string','required':True},
    'scheduledAt':{'type':'string','required':True},
    'state':{'type':'string','required':True,'enum':['scheduled','overdue']},
    'deliveryMode':{'type':'string','required':True,'const':'host'},
}
延迟视图模式={
    'type':'object',
    'additionalProperties':False,
    'properties':{**共有视图属性,'kind':{'type':'string','required':True,'const':'after'},'afterSeconds':{'type':'integer','required':True}},
}
绝对视图模式={
    'type':'object',
    'additionalProperties':False,
    'properties':{**共有视图属性,'kind':{'type':'string','required':True,'const':'at'}},
}
固定频率视图模式={
    'type':'object',
    'additionalProperties':False,
    'properties':{**共有视图属性,'kind':{'type':'string','required':True,'const':'every'},'everySeconds':{'type':'integer','required':True}},
}
每日视图模式={
    'type':'object',
    'additionalProperties':False,
    'properties':{**共有视图属性,'kind':{'type':'string','required':True,'const':'daily'},'time':{'type':'string','required':True},'timeZone':{'type':'string','required':True}},
}
每周视图模式={
    'type':'object',
    'additionalProperties':False,
    'properties':{
        **共有视图属性,
        'kind':{'type':'string','required':True,'const':'weekly'},
        'time':{'type':'string','required':True},
        'timeZone':{'type':'string','required':True},
        'weekdays':{'type':'array','required':True,'items':{'type':'integer'}},
    },
}
定时视图模式={
    'type':'object',
    'additionalProperties':False,
    'properties':{**共有视图属性,'kind':{'type':'string','required':True,'const':'cron'},'expression':{'type':'string','required':True},'timeZone':{'type':'string','required':True}},
}
视图模式={'oneOf':[延迟视图模式,绝对视图模式,固定频率视图模式,每日视图模式,每周视图模式,定时视图模式]}

def 基本错误模式(码):
    '构造恰好两字段的错误模式，并保留其字面 code'
    return {
        'type':'object',
        'additionalProperties':False,
        'properties':{
            'code':{'type':'string','required':True,'const':码},
            'message':{'type':'string','required':True},
        },
    }

错误模式列表=[
    基本错误模式('invalid_prompt'),
    基本错误模式('invalid_selector'),
    基本错误模式('invalid_rule'),
    基本错误模式('invalid_time_zone'),
    基本错误模式('not_future'),
    基本错误模式('time_out_of_range'),
    基本错误模式('frequency_too_high'),
    基本错误模式('subagent_session'),
    基本错误模式('internal_error'),
]
创建输出模式={'oneOf':[视图模式]+错误模式列表}
列出输出模式={'oneOf':[{'type':'array','items':视图模式}]+错误模式列表}
删除输出模式={'oneOf':[
    {'type':'object','additionalProperties':False,'properties':{'id':{'type':'string','required':True},'deleted':{'type':'boolean','required':True,'const':True}}},
    {'type':'object','additionalProperties':False,'properties':{'id':{'type':'string','required':True},'deleted':{'type':'boolean','required':True,'const':False},'code':{'type':'string','required':True,'const':'schedule_not_found'}}},
]+错误模式列表}
更新输出模式={'oneOf':[
    视图模式,
    {
        'type':'object',
        'additionalProperties':False,
        'properties':{
            'id':{'type':'string','required':True},
            'updated':{'type':'boolean','required':True,'const':False},
            'code':{'type':'string','required':True,'enum':['schedule_not_found','schedule_ended','schedule_conflict']},
        },
    },
]+错误模式列表}
创建说明=('在当前会话创建提醒，到期时投递 prompt。'
    +'恰好提供一个时机参数：after_seconds、at、every_seconds、daily、weekly 或 cron。'
    +'该时区中不存在的本地时刻会被跳过；重复的本地时刻只触发一次，取较早的瞬间。'
    +'停机之后，重复提醒只投递最近一次错过的发生。崩溃后投递可能重复。')
列出说明='列出当前会话中的活动提醒。'
删除说明=('删除当前会话中的提醒，无论活动还是已结束。'
    +'删除不会撤回已经入队的提醒消息。')
更新说明=('原地修改提醒并保持其 id。提供新的 title、prompt，或至多一个时机参数；'
    +'省略的字段保持已存储的值。要改相对延迟，请新建一条提醒。')
选择器参数={#创建与更新共用的时机参数，顺序与工具目录一致
    'every_seconds':{
        'type':'number',
        'description':f'以整秒计的固定间隔，至少 {最短固定间隔秒}，对齐到创建时刻；用 schedule_update 修改时会重新对齐到保存时刻。',
    },
    'daily':{
        'type':'object',
        'additionalProperties':False,
        'description':'每天的某个本地时刻。',
        'properties':{
            'time':{'type':'string','required':True,'description':'HH:mm:ss，可选 1 到 3 位小数，例如 23:00:00。'},
            'time_zone':{'type':'string','required':True,'description':'UTC 或 IANA 区域/地点，例如 Asia/Shanghai。'},
        },
    },
    'weekly':{
        'type':'object',
        'additionalProperties':False,
        'description':'在给定星期的某个本地时刻。',
        'properties':{
            'time':{'type':'string','required':True,'description':'HH:mm:ss，可选 1 到 3 位小数，例如 09:00:00。'},
            'time_zone':{'type':'string','required':True,'description':'UTC 或 IANA 区域/地点，例如 Asia/Shanghai。'},
            'weekdays':{
                'type':'array',
                'required':True,
                'description':'ISO 星期，周一为 1，周日为 7，不得重复。',
                'items':{'type':'integer'},
            },
        },
    },
    'cron':{
        'type':'object',
        'additionalProperties':False,
        'description':'某一时区中的五段 Vixie cron 表达式。',
        'properties':{
            'expression':{
                'type':'string',
                'required':True,
                'description':'分 时 日 月 星期，例如 "*/15 9-17 * * 1-5"。当日和星期都受限时，日期命中其中任一即匹配。',
            },
            'time_zone':{'type':'string','required':True,'description':'UTC 或 IANA 区域/地点，例如 Asia/Shanghai。'},
        },
    },
    'at':{
        'description':'绝对目标：带偏移的 RFC 3339 日期时间，或本地日期、时刻和 IANA time_zone。',
        'oneOf':[
            {'type':'string'},
            {'type':'object','additionalProperties':False,'properties':{'date':{'type':'string','required':True},'time':{'type':'string','required':True},'time_zone':{'type':'string','required':True}}},
        ],
    },
}

def 渲染取值(_参数,结果值):
    '每个规范日程取值的确定性模型正文'
    return [{'type':'text','text':紧凑json编码(结果值)}]

def 呈现(标题,种类,原始输入=None):
    '纯 generic 待处理卡片'
    卡片={'card':'generic','title':标题,'kind':种类}
    if 原始输入 is not None:
        卡片['rawInput']=原始输入
    return 卡片

def 内部错误():
    '不宜对外披露的失败所用的稳定错误'
    return {'code':'internal_error','message':'日程操作失败。'}

#子类先于任何更宽的父类。码是工具结果里的公开字段
_输入码表=(
    (日程规则非法,'invalid_rule'),
    (日程提示非法,'invalid_prompt'),
    (日程时区非法,'invalid_time_zone'),
    (日程不在未来,'not_future'),
    (日程时间越界,'time_out_of_range'),
    (日程子体拒绝,'subagent_session'),
)

def 操作错误(错误):
    '输入失败公开码与消息；存储失败收成内部错误'
    for 类型,码 in _输入码表:
        if isinstance(错误,类型):
            return {'code':码,'message':str(错误)}
    return 内部错误()

def 子智能体拒绝(智能体):
    '委托子体不能使用提醒；顶层调用方返回 None'
    if 智能体 is None or 委托深度于(智能体)==0:
        return None
    return {'code':'subagent_session','message':'被委派的子智能体不能使用提醒。'}

def 是安全整数(整数):
    '整值且绝对值不超过最大安全整数，排除布尔'
    if not 是否整值数(整数):
        return False
    return abs(整数)<=最大安全整数

def 非法间隔(间隔秒):
    '给出的固定频率须是不低于域下限的安全整数；未给出则返回 None'
    if 间隔秒 is None:
        return None
    if not 是安全整数(间隔秒):
        return {'code':'invalid_rule','message':'every_seconds 必须是安全整数。'}
    if 间隔秒<最短固定间隔秒:
        return {'code':'frequency_too_high','message':f'every_seconds 必须至少为 {最短固定间隔秒}。'}
    return None

def 校验创建参数(参数):
    '校验开放参数根无法表达的选择器、标题、正文与延迟'
    允许=('prompt','title','after_seconds','at','every_seconds','daily','weekly','cron')
    选择数=0
    for 时机键 in ('after_seconds','at','every_seconds','daily','weekly','cron'):
        if 时机键 in 参数:
            选择数+=1
    有多余键=False
    for 参数键 in 参数:
        if 参数键 not in 允许:
            有多余键=True
    if 有多余键 or 选择数!=1:
        return {'code':'invalid_selector','message':'schedule_create 恰好接受 after_seconds、at、every_seconds、daily、weekly、cron 之一。'}
    if 参数['prompt'].strip()=='':
        return {'code':'invalid_prompt','message':'prompt 去除首尾空白后不得为空。'}
    标题=参数['title']
    if 标题.strip()=='':
        return {'code':'invalid_prompt','message':必填标题消息}
    if len(标题.strip())>标题上限:
        return {'code':'invalid_prompt','message':f'title 最多 {标题上限} 个字符。'}
    if 'after_seconds' in 参数 and not 是否正安全整数(参数['after_seconds']):
        return {'code':'invalid_rule','message':'after_seconds 必须是正安全整数。'}
    间隔=参数['every_seconds'] if 'every_seconds' in 参数 else None
    return 非法间隔(间隔)

def 校验更新参数(参数):
    '校验原地更新的选择器个数、id，以及给出的标题、正文或间隔'
    允许=('id','title','prompt','at','every_seconds','daily','weekly','cron')
    选择数=0
    for 时机键 in ('at','every_seconds','daily','weekly','cron'):#更新不接受相对延迟
        if 时机键 in 参数:
            选择数+=1
    有多余键=False
    for 参数键 in 参数:
        if 参数键 not in 允许:
            有多余键=True
    if 有多余键 or 选择数>1:
        return {'code':'invalid_selector','message':'schedule_update 至多接受 at、every_seconds、daily、weekly、cron 之一。'}
    标识=参数['id']
    if len(标识)==0 or 标识.strip()!=标识:
        return {'code':'invalid_rule','message':'schedule_update 的 id 不得为空，且不能带首尾空白。'}
    if 选择数==0 and 'title' not in 参数 and 'prompt' not in 参数:
        return {'code':'invalid_selector','message':'schedule_update 需要新的 title、prompt，或 at、every_seconds、daily、weekly、cron 之一。'}
    if 'title' in 参数 and 参数['title'].strip()=='':
        return {'code':'invalid_prompt','message':必填标题消息}
    if 'title' in 参数 and len(参数['title'].strip())>标题上限:
        return {'code':'invalid_prompt','message':f'title 最多 {标题上限} 个字符。'}
    if 'prompt' in 参数 and 参数['prompt'].strip()=='':
        return {'code':'invalid_prompt','message':'prompt 去除首尾空白后不得为空。'}
    间隔=参数['every_seconds'] if 'every_seconds' in 参数 else None
    return 非法间隔(间隔)

def 时机变更(参数):
    '更新携带的那一个时机替换；未带时机则返回 None，保留已提交目标'
    if 'at' in 参数:
        return {'kind':'at','at':参数['at']}
    if 'every_seconds' in 参数:
        return {'kind':'every','every_seconds':参数['every_seconds']}
    if 'daily' in 参数:
        return {'kind':'daily','daily':参数['daily']}
    if 'weekly' in 参数:
        return {'kind':'weekly','weekly':参数['weekly']}
    if 'cron' in 参数:
        return {'kind':'cron','cron':参数['cron']}
    return None

def 调用方智能体(执行):
    '取出调用方智能体；没有则是 None'
    return 执行.智能体

def 登记日程工具(日程上下文):
    '在解析出 schedule 服务的作用域登记四个提醒工具'
    def 执行创建(参数,执行):
        '校验后在调用方会话创建提醒'
        智能体=调用方智能体(执行)
        if 智能体 is None:
            return 内部错误()
        拒绝=子智能体拒绝(智能体)
        if 拒绝 is not None:
            return 拒绝
        非法=校验创建参数(参数)
        if 非法 is not None:
            return 非法
        try:
            记录=日程上下文.schedule.create(智能体.session.id,参数)
            return 日程视图(记录,当前毫秒())
        except Exception as 错误:
            return 操作错误(错误)
    def 呈现创建(参数):
        '创建待处理卡片'
        return 呈现('创建提醒','other',参数['prompt'] if 'prompt' in 参数 else None)
    日程上下文.tools.登记(定义工具({
        'name':'schedule_create',
        'description':创建说明,
        'parameters':{
            'prompt':{'type':'string','required':True,'description':'到期时要呈现的提醒内容。'},
            'title':{'type':'string','required':True,'description':f'任务名，最多 {标题上限} 个字符，显示在任务卡片和任务列表中。'},
            'after_seconds':{'type':'number','description':'以整秒计的延迟。'},
            **选择器参数,
        },
        'output':{'schema':创建输出模式,'render':渲染取值},
        'execute':执行创建,
        'presentCall':呈现创建,
    }))
    def 执行列出(_参数,执行):
        '列出调用方会话的活动提醒'
        智能体=调用方智能体(执行)
        if 智能体 is None:
            return 内部错误()
        拒绝=子智能体拒绝(智能体)
        if 拒绝 is not None:
            return 拒绝
        try:
            记录列表=日程上下文.schedule.list({'sessionId':智能体.session.id})
            return [日程视图(记录,当前毫秒()) for 记录 in 记录列表]
        except Exception as 错误:
            return 操作错误(错误)
    def 呈现列出(_参数):
        '列出只读卡片'
        return 呈现('列出提醒','read')
    日程上下文.tools.登记(定义工具({
        'name':'schedule_list',
        'description':列出说明,
        'parameters':{},
        'output':{'schema':列出输出模式,'render':渲染取值},
        'execute':执行列出,
        'presentCall':呈现列出,
    }))
    def 执行删除(参数,执行):
        '按精确 id 删除调用方会话里的提醒'
        if len(参数['id'])==0 or 参数['id'].strip()!=参数['id']:
            return {'code':'invalid_rule','message':'schedule_delete 的 id 不得为空，且不能带首尾空白。'}
        标识=参数['id']
        智能体=调用方智能体(执行)
        if 智能体 is None:
            return 内部错误()
        拒绝=子智能体拒绝(智能体)
        if 拒绝 is not None:
            return 拒绝
        try:
            return 日程上下文.schedule.delete({'sessionId':智能体.session.id,'id':标识})
        except Exception as 错误:
            return 操作错误(错误)
    def 呈现删除(参数):
        '删除待处理卡片'
        return 呈现('删除提醒','other',参数['id'] if 'id' in 参数 else None)
    日程上下文.tools.登记(定义工具({
        'name':'schedule_delete',
        'description':删除说明,
        'parameters':{'id':{'type':'string','required':True,'description':'准确的日程 id。'}},
        'output':{'schema':删除输出模式,'render':渲染取值},
        'execute':执行删除,
        'presentCall':呈现删除,
    }))
    def 执行更新(参数,执行):
        '按观察记录原地更新标题、正文或一个时机'
        #子体或选择器不合法时直接返回稳定错误
        智能体=调用方智能体(执行)
        if 智能体 is None:
            return 内部错误()
        拒绝=子智能体拒绝(智能体)
        if 拒绝 is not None:
            return 拒绝
        非法=校验更新参数(参数)
        if 非法 is not None:
            return 非法
        标识=参数['id']

        #先读活动集，缺席时再查目录。有记录是已结束，没有是从未存在
        try:
            会话标识=智能体.session.id
            期望=None
            for 记录 in 日程上下文.schedule.list({'sessionId':会话标识}):
                if 记录['id']==标识:
                    期望=记录
                    break
            if 期望 is None:
                已结束=False
                for 条目 in 日程上下文.schedule.catalog():
                    if 条目['sessionId']==会话标识 and 条目['id']==标识:
                        已结束=True
                        break
                if 已结束:
                    return {'id':标识,'updated':False,'code':'schedule_ended'}
                return {'id':标识,'updated':False,'code':'schedule_not_found'}

            #用观察到的记录做比较交换，提交成功才换成视图
            变更=时机变更(参数)
            请求={'sessionId':会话标识,'id':标识,'expected':期望}
            if 变更 is not None:
                请求['change']=变更
            if 'title' in 参数:
                请求['title']=参数['title']
            if 'prompt' in 参数:
                请求['prompt']=参数['prompt']
            结果=日程上下文.schedule.update(请求)
            if 'record' in 结果:
                return 日程视图(结果['record'],当前毫秒())
            return 结果
        except Exception as 错误:
            return 操作错误(错误)
    def 呈现更新(参数):
        '更新待处理卡片'
        return 呈现('更新提醒','other',参数['id'] if 'id' in 参数 else None)
    日程上下文.tools.登记(定义工具({
        'name':'schedule_update',
        'description':更新说明,
        'parameters':{
            'id':{'type':'string','required':True,'description':'schedule_list 返回的日程 id。'},
            'title':{'type':'string','description':f'新任务名，最多 {标题上限} 个字符。'},
            'prompt':{'type':'string','description':'新的提醒内容。'},
            **选择器参数,
        },
        'output':{'schema':更新输出模式,'render':渲染取值},
        'execute':执行更新,
        'presentCall':呈现更新,
    }))

class 工具_日程插件:
    '挂载作用域登记四个日程工具；每次调用作用在调用方智能体的会话上'
    依赖=['tools']

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        def 等到日程(日程上下文,*其余):
            'schedule 服务解析后再登记'
            登记日程工具(日程上下文)
        上下文.依赖启动(['schedule'],等到日程)

default=工具_日程插件

__all__=['工具_日程插件']
