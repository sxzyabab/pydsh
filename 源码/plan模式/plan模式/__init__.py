'计划模式是按智能体记录的协作状态：激活时，每次模型请求都会带上部署方拥有的指导段落，`exit_plan_mode` 把完成的计划交给用户审阅，`/plan off` 则让用户直接离开'
import re
from dataclasses import dataclass as 数据类,replace as 替换
from ...基础设施.通用工具 import 获取内部数据,设置内部数据
from ...依赖.cordis import 服务
from ...模型后端.llm import 创建用户消息
from ...交互.命令 import 命令定义标识
from ...内核.工具 import 定义工具
from ...交互.用户提问 import 用户取消提问
from .类型 import 计划投影字段,计划投影
from .异常 import 计划模式错误
from . import 客户端

__all__=[
    '计划模式控制器','默认',
    '计划投影字段','计划投影',
    '退出计划模式','折叠计划模式','有打开回合','上次请求头处计划模式',
]

@数据类
class 未决选择:
    '等下一步提交的目标模式，以及要不要向模型叙述这次切换'
    激活:bool
    叙述:bool

@数据类
class 计划运行:
    '一次 /plan 还没结算时记下的命令号和目标模式'
    命令标识:object
    想要:bool

    def 组字典(自身):
        '检查点会被结构化克隆，运行中的命令按原键保存'
        return {'commandId':自身.命令标识,'wanted':自身.想要}

@数据类
class 计划折叠状态:
    '投影单元里的主机状态。线上视图只有 active 和 pending'
    激活:bool
    想要:object
    运行:object
    上次请求头激活:object

    @classmethod
    def 从字典(类,状态):
        '登记表里是原键字典。缺 running 当成没有在跑的命令'
        运行原始=状态['running'] if 'running' in 状态 else None
        if 运行原始 is None:
            运行=None
        else:
            运行=计划运行(运行原始['commandId'],运行原始['wanted'])
        return 类(状态['active'],状态['wanted'],运行,状态['activeAtLastHeader'])

    def 组字典(自身):
        '交回投影登记表前按原键组回。没有在跑的命令时 running 为 null'
        if 自身.运行 is None:
            运行=None
        else:
            运行=自身.运行.组字典()
        return {
            'active':自身.激活,
            'wanted':自身.想要,
            'running':运行,
            'activeAtLastHeader':自身.上次请求头激活,
        }

@数据类
class 计划指导:
    '部署方写进系统提示的计划段落'
    段落:str

@数据类
class 计划读数:
    '给界面的当前激活，以及还没提交的选择。没有未决时组回的字典不含 pending'
    激活:bool
    未决激活:object=None
    带未决:bool=False

    def 组字典(自身):
        '组合包按 active、pending 读。没有未决选择时不写 pending'
        if 自身.带未决:
            return {'active':自身.激活,'pending':自身.未决激活}
        return {'active':自身.激活}

退出计划模式='exit_plan_mode'
审阅标识='plan-review'
批准标签='批准'
继续规划标签='继续规划'
退出说明=('仅在计划模式中使用。把计划交给用户审阅，批准后离开计划模式。'
    +'以 markdown 发送完整计划，开头是为其命名的 # 标题。'
    +'用户可以批准（从你的下一步起执行该计划），或继续规划——'
    +'反馈经工具结果返回；请修改后再呈交。')
标题行=re.compile(r'^#{1,6}\s+(.+?)\s*$')#ATX 标题
首级标题起头=re.compile(r'^#\s+\S')
计划投影模式={
    'type':'object',
    'additionalProperties':False,
    'properties':{
        'active':{'type':'boolean'},
        'pending':{'type':'boolean'},
    },
    'required':['active','pending'],
}

def 首条标题(计划):
    '计划的第一条 markdown 标题（任意级别）；没有则 None'
    for 计划行 in 计划.split('\n'):
        匹配=标题行.match(计划行)
        if 匹配 is not None:
            return 匹配.group(1)
    return None

def 解析配置(配置):
    '校验部署方拥有的计划指导。缺失、空白、非字符串或未知字段在插件加载时失败，而不是被忽略'
    段落=配置['section'] if 'section' in 配置 else None
    if not isinstance(段落,str):
        raise 计划模式错误('计划模式配置需要字符串 section')
    if 段落.strip()=='':
        raise 计划模式错误('计划模式配置的 section 不能是空白')
    未知=[键 for 键 in 配置.keys() if 键!='section']
    if len(未知)>0:
        raise 计划模式错误('计划模式配置有未知字段 '+', '.join(未知)+'，只接受 section')
    return 计划指导(段落)

def 折叠计划模式(事件列表,终点=None):
    '折叠 `events[0, end)` 之后计划模式是否激活。最后一条 `plan/mode` 胜出；前缀里一条都没有则为未激活'
    if 终点 is None:
        终点=len(事件列表)
    激活=False
    下标=0
    for 事件 in 事件列表:
        if 下标>=终点:
            break
        下标+=1
        if 事件['type']=='plan/mode':
            数据=事件['data'] if 'data' in 事件 else None
            激活=数据['active'] if (数据 is not None and 'active' in 数据) else False
    return 激活

def 有打开回合(事件列表):
    '日志是否持有一个尚未对应 `turn/end` 的已打开回合'
    打开=False
    for 事件 in 事件列表:
        种类=事件['type']
        if 种类=='turn/start':
            打开=True
        elif 种类=='turn/end':
            打开=False
    return 打开

def 上次请求头处计划模式(事件列表):
    '最近一条已记录请求头处的计划状态；第一条头之前为 None'
    最近头=-1
    下标=0
    for 事件 in 事件列表:
        if 事件['type']=='request/header':
            最近头=下标
        下标+=1
    if 最近头<0:
        return None
    return 折叠计划模式(事件列表,最近头+1)

class 计划模式控制器(服务):
    '步骤开始时提交未决选择，并挂上政策、命令和退出工具'
    依赖=['tools','systemPrompt','sessionProjections']
    可选依赖=['userQuestions']#计划审阅走 userQuestions，没有该服务时退出工具拒绝

    def __init__(自身,上下文,配置=None):
        '加载时校验指导，并挂上步骤、提示、投影、命令和退出工具'
        #校验配置，以 planMode 登记服务
        if 配置 is None:
            配置={'section':''}
        super().__init__(上下文,'planMode')
        自身.段落=解析配置(配置).段落
        自身.已拆除=False
        #步骤被接受时提交未决选择，拒绝或没有选择则原样返回
        def 步骤前(派发对象,载荷,下一步):
            '步骤被接受时提交未决选择；可附加叙述消息'
            判定=下一步()
            智能体=载荷['agent']
            未决=获取内部数据(智能体.session,'plan模式.未决意图',None)
            if 判定['kind']=='reject' or 未决 is None:
                return 判定
            叙述=自身.构造切换通知(智能体.session,未决.激活)
            try:
                自身.追加未决选择(智能体.session)
            except Exception as 错误:
                上下文.日志.警告('计划模式未能在步骤开始时写入所选模式：%o',错误)
                return 判定
            if (not 未决.叙述) or 叙述 is None:
                return 判定
            下一判定=dict(判定)
            原有消息=判定['messages'] if 'messages' in 判定 else []
            下一判定['messages']=list(原有消息)+[叙述]
            return 下一判定
        上下文.监听('agent/pre-step',步骤前)
        #拆除时把已拆除标成真，审阅返回后不再写入旧服务
        def 装寿命():
            '拆除时标记 disposed'
            def 拆寿命():
                '标记已拆除'
                自身.已拆除=True
            return 拆寿命
        上下文.副作用(装寿命,'dsh-plan-mode: close service lifetime')
        #只有当前或未决状态激活时，才把部署方指导放进 plan:policy
        def 政策文本(上下文块):
            '按当前（含未决）状态决定是否渲染'
            智能体=上下文块['agent'] if 'agent' in 上下文块 else None
            if 智能体 is None:
                return ''
            未决=获取内部数据(智能体.session,'plan模式.未决意图',None)
            if 未决 is not None:
                激活=未决.激活
            else:
                激活=折叠计划模式(智能体.session.events)
            if 激活:
                return 自身.段落
            return ''
        上下文.systemPrompt.段落({
            'name':'plan:policy',
            'order':上下文.systemPrompt.获取段落顺序('PLAN_POLICY'),
            'text':政策文本,
        })
        #有投影注册表时，把 plan/mode 与 /plan 折成 active 和 pending
        def 投影安装(投影上下文,*其余):
            '计划投影单元：纯双事件折叠，向客户端提供完整 {active, pending}'
            def 初始():
                '默认未激活、无未决'
                return 计划折叠状态(False,None,None,None).组字典()
            def 折叠(状态,事件):
                'command、plan/mode 与 request/header 改内部状态，其余原样返回'
                #投影用 is 判断状态变了没，没改到的事件必须交回同一份字典
                种类=事件['type']
                数据=事件['data'] if 'data' in 事件 else None
                if 种类=='command/run' and 数据 is not None and 数据.get('name')=='plan':
                    if 'args' not in 数据 or 数据['args'] is None:
                        return 状态
                    想要=数据['args'].strip()!='off'#off 以外都是进入
                    内部=计划折叠状态.从字典(状态)
                    return 替换(内部,运行=计划运行(数据['commandId'],想要)).组字典()
                if 种类=='command/done' and 数据 is not None:
                    内部=计划折叠状态.从字典(状态)
                    if 内部.运行 is not None and 数据.get('commandId')==内部.运行.命令标识:
                        if 数据.get('kind')=='success' and 内部.运行.想要!=内部.激活:
                            想要=内部.运行.想要
                        else:
                            想要=None
                        return 替换(内部,想要=想要,运行=None).组字典()
                if 种类=='plan/mode':
                    内部=计划折叠状态.从字典(状态)
                    return 替换(内部,激活=数据['active'],想要=None).组字典()
                if 种类=='request/header':
                    内部=计划折叠状态.从字典(状态)
                    return 替换(内部,上次请求头激活=内部.激活).组字典()
                return 状态
            def 视图(状态):
                '内部状态 → 线上值'
                内部=计划折叠状态.从字典(状态)
                if 内部.运行 is None:
                    想要=内部.想要
                else:
                    想要=内部.运行.想要
                return {
                    'active':内部.激活,
                    'pending':想要 is not None and 想要!=内部.激活,
                }
            投影上下文.sessionProjections.登记({
                'key':'plan',
                'schema':计划投影模式,
                'init':初始,
                'apply':折叠,
                'view':视图,
                'stateVersion':3,
            })
        上下文.依赖启动(['sessionProjections'],投影安装)
        #有命令注册表时登记 /plan
        def 命令安装(命令上下文,*其余):
            '仅当组合了命令注册表时命令子插件才激活'
            def 处理(调用):
                'off 离开计划模式；其他输入进入，附言和附件变成用户消息'
                #读出文本和附件，缺省当空
                智能体=调用['agent']
                原文=调用['rawInput'] if 'rawInput' in 调用 else ''
                if 原文 is None:
                    原文=''
                消息=原文.strip()
                附件=调用['attachments'] if 'attachments' in 调用 else ()
                if 附件 is None:
                    附件=()
                if 消息=='off' and len(附件)>0:
                    return {'kind':'error','text':'关闭计划模式时不能带附件。'}
                #off 按选择结果回执
                if 消息=='off':
                    结果=自身.选择计划模式(智能体,False)
                    if 结果=='committed':
                        return {'kind':'success','text':'已关闭计划模式。'}
                    if 结果=='queued':
                        return {'kind':'success','text':'将在下一步离开计划模式。'}
                    if 结果=='cancelled':
                        return {'kind':'success','text':'已取消进入计划模式。'}
                    if 折叠计划模式(智能体.session.events):
                        return {'kind':'success','text':'将在下一步离开计划模式。'}
                    return {'kind':'success','text':'计划模式本来就是关闭的。'}
                #进入计划模式；有附言或附件时注入一条用户消息
                结局=自身.选择计划模式(智能体,True)
                if 消息!='' or len(附件)>0:
                    内容列表=[*附件]
                    if 消息!='':
                        内容列表.append({'type':'text','text':消息})
                    智能体.转向(创建用户消息({
                        'content':内容列表,
                        'source':{'kind':'user'},
                    }))
                if 结局=='committed':
                    回执='已进入计划模式。用 /plan off 离开。'
                else:
                    回执='将在下一步进入计划模式。用 /plan off 离开。'
                return {'kind':'success','text':回执}
            命令上下文.commands.登记({
                'definitionId':命令定义标识('@deepseek-ai/dsh-plan-mode'),
                'name':'plan',
                'description':'进入或离开计划模式',
                'input':{'hint':'[off|message]','attachments':True},
                'handler':处理,
            })
        上下文.依赖启动(['commands'],命令安装)
        #exit_plan_mode 把计划交给用户，批准后排队离开
        def 执行(参数,执行上下文):
            '向用户审阅计划，批准则排队离开'
            #不在计划模式、计划不以 # 标题起头、或没有提问通道时拒绝
            智能体=执行上下文.智能体
            if 智能体 is None:
                raise 计划模式错误(退出计划模式+' 需要调用方智能体（没有可切换的会话）')
            if not 折叠计划模式(智能体.session.events):
                raise 计划模式错误(退出计划模式+' 仅在计划模式可用')
            计划=参数['plan']
            if 计划 is None:
                计划=''
            if 首级标题起头.search(计划.strip()) is None:
                raise 计划模式错误(退出计划模式+' 需要一份以 # 标题开头的非空 markdown 计划')
            交互=上下文.获取服务('userQuestions',False)
            if 交互 is None:
                raise 计划模式错误('没有可用于审阅计划的用户提问通道；请让用户改为切换会话模式')
            def 问():
                '弹出审阅'
                return 交互.ask({
                    'questions':[{
                        'id':审阅标识,
                        'header':'计划审阅',
                        'question':'批准此计划并离开计划模式？',
                        'detail':计划,
                        'options':[
                            {'label':批准标签,'description':'离开计划模式；从下一步起执行该计划。'},
                            {'label':继续规划标签,'description':'保持计划模式；反馈会回到模型。'},
                        ],
                        'intent':{'kind':'plan-review','approve':批准标签,'callId':执行上下文.调用号},
                    }],
                    'agent':智能体,
                })
            try:#把取消审阅说成用户要发言
                答案=问()
            except 用户取消提问:
                raise 计划模式错误('用户关掉了计划审阅，改为直接发言；'
                    +'保持计划模式，停在这里，等待他们的消息。')
            #服务已换，或不是干净的批准，就把反馈退回模型
            if 自身.已拆除:
                raise 计划模式错误('计划审阅期间 plan-mode 服务已重新加载；请再次呈交计划')
            审阅项列表=[]
            答案列表=答案['answers'] if 'answers' in 答案 else []
            for 条目 in 答案列表:
                if 条目['id']==审阅标识:
                    审阅项列表.append(条目)
            条目=审阅项列表[0] if len(审阅项列表)==1 else None
            所选=条目['selected'] if 条目 is not None and 'selected' in 条目 else None
            if (所选 is None) or len(所选)!=1 or 所选[0]!=批准标签 or (条目 is not None and 'custom' in 条目 and 条目['custom'] is not None):
                反馈=条目['custom'] if 条目 is not None and 'custom' in 条目 else None
                if 反馈 is None:
                    反馈=''
                if 反馈=='':
                    raise 计划模式错误('用户选择继续规划；请修改计划并再次呈交。')
                raise 计划模式错误('用户选择继续规划；他们的反馈：'+反馈)
            设置内部数据(智能体.session,'plan模式.未决意图',未决选择(False,False))
            return {'approved':True}
        def 呈现调用(参数):
            '调用卡片：标题取计划首条标题'
            计划=参数['plan']
            标题=首条标题(计划) if 计划 is not None else None
            if 标题 is None:
                标题='计划'
            return {
                'card':'generic',
                'title':标题,
                'kind':'other',
                'content':[{'type':'text','text':计划}],
            }
        def 呈现结果(_参数,结果):
            '结果卡片'
            return {
                'card':'generic',
                'title':'计划审阅',
                'content':结果['content'] if 'content' in 结果 else None,
            }
        def 渲染成功(*位置参数):
            '模型可见成功文案'
            return [{'type':'text','text':'计划已批准——已退出计划模式；从你的下一步起执行该计划。'}]
        上下文.tools.登记(定义工具({
            'name':退出计划模式,
            'description':退出说明,
            'parameters':{
                'plan':{'type':'string','required':True,'description':'完整计划，markdown 格式，以为其命名的 # 标题开头。'},
            },
            'output':{
                'schema':{
                    'type':'object',
                    'additionalProperties':False,
                    'properties':{
                        'approved':{'type':'boolean','const':True,'required':True},
                    },
                },
                'render':渲染成功,
            },
            'execute':执行,
            'presentCall':呈现调用,
            'presentResult':呈现结果,
        }))

    def 获取计划状态(自身,智能体):
        '读取已记录的计划状态，以及等待下一个被接受的回合内 pre-step 的所选状态'
        激活=折叠计划模式(智能体.session.events)
        未决=获取内部数据(智能体.session,'plan模式.未决意图',None)
        if 未决 is None:
            return 计划读数(激活).组字典()
        return 计划读数(激活,未决.激活,True).组字典()

    def 选择计划模式(自身,智能体,激活):
        '选择计划模式是否应激活。回合之间立刻追加变更；打开回合期间选择保持待定，直到下一个被接受的回合内 pre-step。重复选择当前或已待定状态是空操作。返回 `committed`、`queued`、`cancelled` 或 `noop`'
        会话=智能体.session
        未决=获取内部数据(会话,'plan模式.未决意图',None)
        if 未决 is not None:
            目标=未决.激活
        else:
            目标=折叠计划模式(会话.events)
        if 激活==目标:
            return 'noop'
        if 有打开回合(会话.events):
            设置内部数据(会话,'plan模式.未决意图',未决选择(激活,True))
            if 折叠计划模式(会话.events)==激活:
                return 'cancelled'
            return 'queued'
        if 激活==折叠计划模式(会话.events):
            设置内部数据(会话,'plan模式.未决意图',None)
            return 'cancelled'
        会话.追加('plan/mode',{'active':激活})
        设置内部数据(会话,'plan模式.未决意图',None)
        叙述=自身.构造切换通知(会话,激活)
        if 叙述 is not None:
            智能体.注入(叙述)
        return 'committed'

    def 追加未决选择(自身,会话):
        '在下一次请求组装之前追加一条未决选择'
        未决=获取内部数据(会话,'plan模式.未决意图',None)
        if 未决 is None:
            return
        目标=未决.激活
        if 目标==折叠计划模式(会话.events):
            设置内部数据(会话,'plan模式.未决意图',None)
            return
        会话.追加('plan/mode',{'active':目标})
        设置内部数据(会话,'plan模式.未决意图',None)

    def 构造切换通知(自身,会话,目标):
        '当最近一条已记录请求头描述的是另一模式时，构造用户切换通知'
        上次模式=上次请求头处计划模式(会话.events)
        if 上次模式 is None or 上次模式==目标:
            return None
        if 目标:
            文本='用户已将此会话切换到计划模式。'
        else:
            文本='用户已将此会话切换回默认模式。'
        return 创建用户消息({
            'content':[{'type':'text','text':文本}],
            'source':{'kind':'plan-mode','form':'notice','summary':文本},
        })

default=默认=计划模式控制器#中文默认导出
