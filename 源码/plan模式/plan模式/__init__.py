'计划模式是按智能体记录的协作状态：激活时，每次模型请求都会带上部署方拥有的指导段落，`exit_plan_mode` 把完成的计划交给用户审阅，`/plan off` 则让用户直接离开'
from __future__ import annotations
import re
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类,replace as 替换
from ...基础设施.通用工具 import 获取内部数据,设置内部数据
from ...依赖.cordis import 服务
from ...模型后端.llm import 消息工具
from ...交互.命令 import 命令定义标识,命令成功结果,命令失败结果
from ...内核.工具 import 工具定义工具
from ...交互.用户提问 import 用户取消提问,提问请求
from ...会话.会话投影 import 投影定义
from . import (
    客户端,
    异常,
    类型,
)
from .异常 import 计划模式错误
from .类型 import 计划投影
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件
    from ...交互.命令 import 命令调用

__all__=[
    '计划模式控制器','计划投影','计划读数',
]

@数据类(frozen=True)
class 未决选择:
    '等下一步提交的目标模式，以及要不要向模型叙述这次切换'
    激活:bool
    叙述:bool

@数据类(frozen=True)
class 计划运行:
    '一次 /plan 还没结算时记下的命令号和目标模式'
    命令标识:str
    想要:bool

    @classmethod
    def 从原始(类,原始:object)->计划运行:
        '把投影检查点里的 running 还原成命令号与目标模式'
        return 类(原始['commandId'],原始['wanted'])

    def 转字典(自身)->dict:
        '交出投影检查点里的 running，键名是线协议原文'
        return {'commandId':自身.命令标识,'wanted':自身.想要}

@数据类(frozen=True)
class 计划折叠状态:
    '投影单元里的主机状态。线上视图只有 active 和 pending'
    激活:bool
    想要:bool|None
    运行:计划运行|None
    上次请求头激活:bool|None

    @classmethod
    def 从原始(类,状态:object)->计划折叠状态:
        '还原投影检查点。缺 running 当成没有在跑的命令'
        运行原始=状态['running'] if 'running' in 状态 else None
        if 运行原始 is None:
            运行=None
        else:
            运行=计划运行.从原始(运行原始)
        return 类(状态['active'],状态['wanted'],运行,状态['activeAtLastHeader'])

    @classmethod
    def 初态(类)->计划折叠状态:
        '空日志：未激活、没有选择、没有在跑的命令，也没有请求头'
        return 类(False,None,None,None)

    @classmethod
    def 折入(类,检查点:object,事件:会话事件)->object:
        '把一条事件折进检查点。无关事件原样交回，注册表按 is 判断状态变没变'
        if 事件.类型 not in ('command/run','command/done','plan/mode','request/header'):
            return 检查点
        内部=类.从原始(检查点)
        下一=内部.吸收(事件)
        return 检查点 if 下一 is 内部 else 下一.转字典()

    def 吸收(自身,事件:会话事件)->计划折叠状态:
        '按事件种类算出下一状态；这一条不改变状态时交回自身'
        种类=事件.类型
        数据=事件.数据
        if 种类=='command/run':
            if 数据 is None or 'name' not in 数据 or 数据['name']!='plan':
                return 自身
            if 'args' not in 数据 or 数据['args'] is None:
                return 自身
            return 替换(自身,运行=计划运行(数据['commandId'],数据['args'].strip()!='off'))
        if 种类=='command/done':
            if 数据 is None or 自身.运行 is None or 'commandId' not in 数据 or 数据['commandId']!=自身.运行.命令标识:
                return 自身
            if 'kind' in 数据 and 数据['kind']=='success' and 自身.运行.想要!=自身.激活:
                想要=自身.运行.想要
            else:
                想要=None
            return 替换(自身,想要=想要,运行=None)
        if 种类=='plan/mode':
            return 替换(自身,激活=数据['active'],想要=None)
        return 替换(自身,上次请求头激活=自身.激活)#折入已按四种种类筛过，剩下的只有 request/header

    def 转字典(自身)->dict:
        '交出投影检查点。没有在跑的命令时 running 为 null'
        运行=None if 自身.运行 is None else 自身.运行.转字典()
        return {'active':自身.激活,'wanted':自身.想要,'running':运行,
            'activeAtLastHeader':自身.上次请求头激活}

    def 视图(自身)->计划投影:
        '交出线上计划投影。在跑的命令优先于已记的选择'
        想要=自身.想要 if 自身.运行 is None else 自身.运行.想要
        return 计划投影(自身.激活,想要 is not None and 想要!=自身.激活)

@数据类(frozen=True)
class 计划指导:
    '部署方写进系统提示的计划段落'
    段落:str

    @classmethod
    def 从配置(类,配置:dict)->计划指导:
        '校验部署方拥有的计划指导。缺失、空白、非字符串或未知字段在插件加载时失败，而不是被忽略'
        段落=配置['section'] if 'section' in 配置 else None
        if not isinstance(段落,str):
            raise 计划模式错误('计划模式配置需要字符串 section')
        if 段落.strip()=='':
            raise 计划模式错误('计划模式配置的 section 不能是空白')
        未知=[键 for 键 in 配置.keys() if 键!='section']
        if len(未知)>0:
            raise 计划模式错误('计划模式配置有未知字段 '+', '.join(未知)+'，只接受 section')
        return 类(段落)

@数据类(frozen=True)
class 计划读数:
    '给界面的当前激活，以及还没提交的选择。没有未决时组出的字典不含 pending'
    激活:bool
    未决激活:bool|None=None
    带未决:bool=False

    @classmethod
    def 从未决(类,激活:bool,未决:未决选择|None)->计划读数:
        '把已记激活与可选的未决选择收成读数'
        if 未决 is None:
            return 类(激活)
        return 类(激活,未决.激活,True)

    def 转字典(自身)->dict:
        '写成界面可读的 active 与可选 pending。没有未决选择时不写 pending'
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
class 计划日志工具:
    '会话日志上的计划模式读数：最后一条 plan/mode 决定激活，最近一条请求头记下当时的模式，回合边界决定选择能否立即提交'

    @staticmethod
    def 折叠计划模式(事件列表:list,终点:int|None=None)->bool:
        '折叠 `events[0, end)` 之后计划模式是否激活。最后一条 `plan/mode` 胜出；前缀里一条都没有则为未激活'
        if 终点 is None:
            终点=len(事件列表)
        激活=False
        下标=0
        for 事件 in 事件列表:
            if 下标>=终点:
                break
            下标+=1
            if 事件.类型=='plan/mode':
                数据=事件.数据
                激活=数据['active'] if (数据 is not None and 'active' in 数据) else False
        return 激活

    @staticmethod
    def 有打开回合(事件列表:list)->bool:
        '日志是否持有一个尚未对应 `turn/end` 的已打开回合'
        打开=False
        for 事件 in 事件列表:
            种类=事件.类型
            if 种类=='turn/start':
                打开=True
            elif 种类=='turn/end':
                打开=False
        return 打开

    @staticmethod
    def 上次请求头处计划模式(事件列表:list)->bool|None:
        '最近一条已记录请求头处的计划状态；第一条头之前为 None'
        最近头=-1
        下标=0
        for 事件 in 事件列表:
            if 事件.类型=='request/header':
                最近头=下标
            下标+=1
        if 最近头<0:
            return None
        return 计划日志工具.折叠计划模式(事件列表,最近头+1)

class 计划模式控制器(服务):
    '步骤开始时提交未决选择，并挂上政策、命令和退出工具'
    依赖=['tools','systemPrompt','sessionProjections']
    可选依赖=['userQuestions']#计划审阅走 userQuestions，没有该服务时退出工具拒绝

    def __init__(自身,上下文:上下文,配置:dict|None=None):
        '加载时校验指导，并挂上步骤、提示、投影、命令和退出工具'
        #校验配置，以 planMode 登记服务
        if 配置 is None:
            raise 计划模式错误('计划模式配置需要字符串 section')
        super().__init__(上下文,'planMode')
        自身.段落=计划指导.从配置(配置).段落
        自身.已拆除=False
        #步骤被接受时提交未决选择，拒绝或没有选择则原样返回
        def 步骤前(派发对象:object,载荷:dict,下一步:可调用)->object:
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
        def 装寿命()->可调用:
            '拆除时标记 disposed'
            def 拆寿命():
                '标记已拆除'
                自身.已拆除=True
            return 拆寿命
        上下文.副作用(装寿命,'dsh-plan-mode: close service lifetime')
        #只有当前或未决状态激活时，才把部署方指导放进 plan:policy
        def 政策文本(上下文块:dict)->str:
            '按当前（含未决）状态决定是否渲染'
            智能体=上下文块['agent'] if 'agent' in 上下文块 else None
            if 智能体 is None:
                return ''
            未决=获取内部数据(智能体.session,'plan模式.未决意图',None)
            if 未决 is not None:
                激活=未决.激活
            else:
                激活=计划日志工具.折叠计划模式(智能体.session.events)
            if 激活:
                return 自身.段落
            return ''
        上下文.systemPrompt.段落({
            'name':'plan:policy',
            'order':上下文.systemPrompt.获取段落顺序('PLAN_POLICY'),
            'text':政策文本,
        })
        #有投影注册表时，把 plan/mode 与 /plan 折成 active 和 pending
        def 投影安装(投影上下文:上下文,*其余:object):
            '计划投影单元：纯双事件折叠，向客户端提供完整 {active, pending}'
            def 初始()->dict:
                '默认未激活、无未决'
                return 计划折叠状态.初态().转字典()
            def 折叠(状态:object,事件:会话事件)->object:
                'command、plan/mode 与 request/header 改内部状态，其余交回同一份检查点'
                return 计划折叠状态.折入(状态,事件)
            def 视图(状态:object)->dict:
                '内部状态 → 线上值'
                return 计划折叠状态.从原始(状态).视图().转字典()
            投影上下文.sessionProjections.登记(投影定义(
                'plan',3,None,初始,折叠,
            ))
        上下文.依赖启动(['sessionProjections'],投影安装)
        #有命令注册表时登记 /plan
        def 命令安装(命令上下文:上下文,*其余:object):
            '仅当组合了命令注册表时命令子插件才激活'
            def 处理(调用:命令调用)->object:
                'off 离开计划模式；其他输入进入，附言和附件变成用户消息'
                #读出文本和附件，缺省当空
                智能体=调用.智能体
                原文=调用.原文
                if 原文 is None:
                    原文=''
                消息=原文.strip()
                附件=调用.附件
                if 附件 is None:
                    附件=()
                if 消息=='off' and len(附件)>0:
                    return 命令失败结果('关闭计划模式时不能带附件。')
                #off 按选择结果回执
                if 消息=='off':
                    结果=自身.选择计划模式(智能体,False)
                    if 结果=='committed':
                        return 命令成功结果('已关闭计划模式。')
                    if 结果=='queued':
                        return 命令成功结果('将在下一步离开计划模式。')
                    if 结果=='cancelled':
                        return 命令成功结果('已取消进入计划模式。')
                    if 计划日志工具.折叠计划模式(智能体.session.events):
                        return 命令成功结果('将在下一步离开计划模式。')
                    return 命令成功结果('计划模式本来就是关闭的。')
                #进入计划模式；有附言或附件时注入一条用户消息
                结局=自身.选择计划模式(智能体,True)
                if 消息!='' or len(附件)>0:
                    内容列表=[*附件]
                    if 消息!='':
                        内容列表.append({'type':'text','text':消息})
                    智能体.转向(消息工具.创建用户消息({
                        'content':内容列表,
                        'source':{'kind':'user'},
                    }))
                if 结局=='committed':
                    回执='已进入计划模式。用 /plan off 离开。'
                else:
                    回执='将在下一步进入计划模式。用 /plan off 离开。'
                return 命令成功结果(回执)
            命令上下文.commands.登记({
                'definitionId':命令定义标识('@deepseek-ai/dsh-plan-mode'),
                'name':'plan',
                'description':'进入或离开计划模式',
                'input':{'hint':'[off|message]','attachments':True},
                'handler':处理,
            })
        上下文.依赖启动(['commands'],命令安装)
        #exit_plan_mode 把计划交给用户，批准后排队离开
        def 执行(参数:dict,执行上下文:object)->dict:
            '向用户审阅计划，批准则排队离开'
            #不在计划模式、计划不以 # 标题起头、或没有提问通道时拒绝
            智能体=执行上下文.智能体
            if 智能体 is None:
                raise 计划模式错误(退出计划模式+' 需要调用方智能体（没有可切换的会话）')
            if not 计划日志工具.折叠计划模式(智能体.session.events):
                raise 计划模式错误(退出计划模式+' 仅在计划模式可用')
            计划=参数['plan']
            if 计划 is None:
                计划=''
            if 首级标题起头.search(计划.strip()) is None:
                raise 计划模式错误(退出计划模式+' 需要一份以 # 标题开头的非空 markdown 计划')
            交互=上下文.获取服务('userQuestions',False)
            if 交互 is None:
                raise 计划模式错误('没有可用于审阅计划的用户提问通道；请让用户改为切换会话模式')
            def 问()->object:
                '弹出审阅'
                return 交互.提问(提问请求.从原始({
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
                }))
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
        def 呈现调用(参数:dict)->dict:
            '调用卡片：标题取计划首条 markdown 标题（任意级别）'
            计划=参数['plan']
            标题=None
            if 计划 is not None:
                for 计划行 in 计划.split('\n'):
                    匹配=标题行.match(计划行)
                    if 匹配 is not None:
                        标题=匹配.group(1)
                        break
            if 标题 is None:
                标题='计划'
            return {
                'card':'generic',
                'title':标题,
                'kind':'other',
                'content':[{'type':'text','text':计划}],
            }
        def 呈现结果(_参数:object,结果:dict)->dict:
            '结果卡片'
            return {
                'card':'generic',
                'title':'计划审阅',
                'content':结果['content'] if 'content' in 结果 else None,
            }
        def 渲染成功(*位置参数:object)->list:
            '模型可见成功文案'
            return [{'type':'text','text':'计划已批准——已退出计划模式；从你的下一步起执行该计划。'}]
        上下文.tools.登记(工具定义工具.定义工具({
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

    def 获取计划状态(自身,智能体:object)->计划读数:
        '读取已记录的计划状态，以及等待下一个被接受的回合内 pre-step 的所选状态'
        激活=计划日志工具.折叠计划模式(智能体.session.events)
        未决=获取内部数据(智能体.session,'plan模式.未决意图',None)
        return 计划读数.从未决(激活,未决)

    def 选择计划模式(自身,智能体:object,激活:bool)->str:
        '选择计划模式是否应激活。回合之间立刻追加变更；打开回合期间选择保持待定，直到下一个被接受的回合内 pre-step。重复选择当前或已待定状态是空操作。返回 `committed`、`queued`、`cancelled` 或 `noop`'
        会话=智能体.session
        已记=计划日志工具.折叠计划模式(会话.events)
        未决=获取内部数据(会话,'plan模式.未决意图',None)
        if 未决 is None:
            目标=已记
        else:
            目标=未决.激活
        if 激活==目标:
            return 'noop'
        if 计划日志工具.有打开回合(会话.events):
            设置内部数据(会话,'plan模式.未决意图',未决选择(激活,True))
            if 已记==激活:
                return 'cancelled'
            return 'queued'
        if 激活==已记:
            设置内部数据(会话,'plan模式.未决意图',None)
            return 'cancelled'
        会话.追加('plan/mode',{'active':激活})
        设置内部数据(会话,'plan模式.未决意图',None)
        叙述=自身.构造切换通知(会话,激活)
        if 叙述 is not None:
            智能体.注入(叙述)
        return 'committed'

    def 追加未决选择(自身,会话:会话):
        '在下一次请求组装之前追加一条未决选择'
        未决=获取内部数据(会话,'plan模式.未决意图',None)
        if 未决 is None:
            return
        if 未决.激活==计划日志工具.折叠计划模式(会话.events):
            设置内部数据(会话,'plan模式.未决意图',None)
            return
        会话.追加('plan/mode',{'active':未决.激活})
        设置内部数据(会话,'plan模式.未决意图',None)

    def 构造切换通知(自身,会话:会话,目标:bool)->object:
        '当最近一条已记录请求头描述的是另一模式时，构造用户切换通知'
        上次模式=计划日志工具.上次请求头处计划模式(会话.events)
        if 上次模式 is None or 上次模式==目标:
            return None
        if 目标:
            文本='用户已将此会话切换到计划模式。'
        else:
            文本='用户已将此会话切换回默认模式。'
        return 消息工具.创建用户消息({
            'content':[{'type':'text','text':文本}],
            'source':{'kind':'plan-mode','form':'notice','summary':文本},
        })

default=计划模式控制器
