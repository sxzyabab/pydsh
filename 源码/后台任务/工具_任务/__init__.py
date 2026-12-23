'面向模型的 job_output、job_list、job_kill 工具，架在 jobs 服务上'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from ...基础设施.通用工具 import utf8字节数
from ...基础设施.通用工具 import 紧凑json编码
from ...基础设施.通用工具 import 获取内部数据,设置内部数据
from ...依赖.schemastery import 数字字段,枚举字段
from ...内核.工具 import 工具定义工具,工具参数错误
from ...模型后端.llm import 消息工具
from ...工具.输出保留 import 文本保留器
from .渲染 import 公开任务,状态行,渲染模型增量
from .异常 import 工具任务错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行
    from ..后台任务 import 任务投影,任务读取结果,任务事件

__all__=[
    '公开任务模式','配置','完成投递','工具任务错误','工具_任务插件',
]

公开任务模式={
    'type':'object',
    'additionalProperties':False,
    'properties':{
        'id':{'type':'string','required':True},
        'kind':{'type':'string','required':True},
        'label':{'type':'string','required':True},
        'status':{
            'type':'string',
            'required':True,
            'enum':['running','stopping','completed','killed','failed'],
        },
        'detail':{'type':'string'},
        'startedAt':{'type':'integer','required':True},
        'finishedAt':{'type':'integer'},
    },
}
配置={
    'waitTimeoutMs':数字字段(最小=1,默认值=30000),
    'maxWaitTimeoutMs':数字字段(最小=1,默认值=600000),
    'completionDelivery':枚举字段('quiet','wakeup',默认值='wakeup'),
    'maxConsecutiveWakes':数字字段(最小=1),
}
完成投递=('quiet','wakeup')

def 保留尾部(文本:str,最大字节:int)->str:
    '按尾部策略压进字节上限'
    保留器=文本保留器(后缀字节=最大字节)
    保留器 << 文本
    return 保留器.收尾().文本

def 保留头部(文本:str,最大字节:int)->str:
    '按头部策略压进字节上限'
    保留器=文本保留器(前缀字节=最大字节)
    保留器 << 文本
    return 保留器.收尾().文本

def 后缀适配(正文:str,后缀:str,最大字节:int|None,省略标记:str)->str:
    '在上限内拼接内容与后缀'
    全文=正文+后缀
    if 最大字节 is None or utf8字节数(全文)<=最大字节:
        return 全文
    固定=('' if 正文.endswith(省略标记.lstrip()) else 省略标记)+后缀
    固定字节=utf8字节数(固定)
    if 固定字节>=最大字节:
        return 保留尾部(固定,最大字节)
    return 保留尾部(正文,最大字节-固定字节)+固定

def 完成摘要(任务:任务投影)->str:
    'notice 形态折叠行里，一条已结算任务的一行说明'
    return 消息工具.截上下文摘要(任务.种类+' '+任务.标签+' '+状态行(公开任务(任务)))

def 适配完成通知(任务:任务投影)->str:
    '把完成通知压进生产者输出上限'
    前缀='后台任务 '+str(任务.标识)
    细节='（'+str(任务.种类)+'：'+str(任务.标签)+'）已结束 '+状态行(公开任务(任务))
    动作='\n已完成；请用 job_output。'
    全文=前缀+细节+'。用 job_output 读取它的输出。'
    最大字节=任务.输出上限字节
    if 最大字节 is None or utf8字节数(全文)<=最大字节:
        return 全文
    省略='\n[通知已截断]'
    固定=前缀+省略+动作
    固定字节=utf8字节数(固定)
    if 固定字节<=最大字节:
        if 固定字节==最大字节:
            return 固定
        return 前缀+保留头部(细节,最大字节-固定字节)+省略+动作
    紧凑=前缀+动作
    紧凑字节=utf8字节数(紧凑)
    if 紧凑字节<=最大字节:
        return 紧凑
    动作字节=utf8字节数(动作)
    if 动作字节>=最大字节:
        return 保留尾部(动作,最大字节)
    return 保留头部(前缀,最大字节-动作字节)+动作

def 单文本原文(内容:object)->str|None:
    '恰好一块文本时抽出原文，否则为 None'
    if 内容 is None or len(内容)!=1:
        return None
    块=内容[0]
    if 块['type']!='text':
        return None
    return 块['text']

def 有界单文本(内容:object,最大字节:int)->list|None:
    '把单文本块压进上限；非单文本则不动'
    文本=单文本原文(内容)
    if 文本 is None:
        return None
    return [{'type':'text','text':后缀适配(文本,'',最大字节,'\n[结果已截断]')}]

def 调用方标识(执行:工具执行)->object:
    '工具执行所属智能体的会话标识'
    智能体=执行.智能体
    if 智能体 is None:
        return None
    return 智能体.id

def 可见输出上限(上下文:上下文,执行:工具执行)->int|None:
    'job_output 与 job_kill 所点名任务的生产者上限'
    工具名=执行.工具名
    if 工具名!='job_output' and 工具名!='job_kill':
        return None
    参数=执行.参数
    任务号=参数['job_id'] if 参数 is not None and 'job_id' in 参数 else None
    if (not isinstance(任务号,str)) or len(任务号)==0:
        return None
    for 快照 in 上下文.jobs.列出(调用方标识(执行)):
        if 快照.标识==任务号:
            return 快照.输出上限字节
    return None

def 校验任务号(任务号:str)->str:
    '校验 ParameterSchemaSpec 表达不了的非空约束'
    if len(任务号)==0:
        raise 工具参数错误(['非法的 job_id：需要非空字符串，实际得到 '+紧凑json编码(任务号)])
    return 任务号

def 呈现任务调用(标题:str,种类:str,原始输入:object=None)->dict:
    '三个通用任务控制共用的待决呈现'
    视图={'card':'generic','title':标题,'kind':种类}
    if 原始输入 is not None:
        视图['rawInput']=原始输入
    return 视图

def 读取正文(读取:任务读取结果)->dict:
    '消费增量、一次结果、再加状态行'
    溢出=读取.任务.输出.溢出路径
    增量=渲染模型增量(读取.分块,读取.有损,溢出)
    结果=读取.结果
    if 结果 is None:
        文本=增量
    else:
        连接='\n' if len(增量)>0 and (not 增量.endswith('\n')) else ''
        文本=增量+连接+结果
    return {'text':文本,'job':公开任务(读取.任务)}

class 工具_任务插件:
    '挂接控制器、完成投递、系统提示，并登记三个面向模型的任务工具'
    依赖=['tools','jobs','systemPrompt']
    可选依赖=['agents']#完成通知要投给在线智能体；缺了只记警告
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        #读出等待和唤醒上限，非法组合直接拒绝
        上下文=自身.上下文
        配置值=自身.配置值
        等待缺省=配置值['waitTimeoutMs'] if 'waitTimeoutMs' in 配置值 else 30000
        等待上限=配置值['maxWaitTimeoutMs'] if 'maxWaitTimeoutMs' in 配置值 else 600000
        投递=配置值['completionDelivery'] if 'completionDelivery' in 配置值 else 'wakeup'
        唤醒预算=配置值['maxConsecutiveWakes'] if 'maxConsecutiveWakes' in 配置值 else None
        if 等待缺省>等待上限:
            raise 工具任务错误('tool-jobs：waitTimeoutMs（'+str(等待缺省)+'）超过 maxWaitTimeoutMs（'+str(等待上限)+'）')
        if 唤醒预算 is not None:
            if isinstance(唤醒预算,bool):
                整数预算=False
            elif isinstance(唤醒预算,int):
                整数预算=True
            elif isinstance(唤醒预算,float) and 唤醒预算.is_integer():
                整数预算=True
            else:
                整数预算=False
            if not 整数预算:
                raise 工具任务错误('tool-jobs：maxConsecutiveWakes（'+str(唤醒预算)+'）必须是整数个回合')
            唤醒预算=int(唤醒预算)
        #用户发言时清掉连续唤醒计数
        if 投递=='wakeup' and 唤醒预算 is not None:
            def 认领收件箱(派发对象:object,载荷:dict):
                '用户输入重置连续唤醒预算'
                智能体=载荷['agent']
                消息=载荷['message']
                来源=消息['source'] if 消息 is not None and 'source' in 消息 else None
                if 来源 is not None and 来源['kind']=='user':
                    设置内部数据(智能体,'工具_任务.花掉的唤醒',0)
            上下文.监听('agent/inbox/claimed',认领收件箱)
        #执行前记下这次能看见的输出上限，收口时再按它截断
        def 预执行(派发对象:object,执行:工具执行,下一步:可调用)->object:
            '插到 tools/pre-execute 链前，记下本次可见上限'
            最大字节=可见输出上限(上下文,执行)
            if 最大字节 is not None:
                设置内部数据(执行,'工具_任务.输出上限',最大字节)
            return 下一步()
        上下文.监听('tools/pre-execute',预执行,{'前置':True})
        def 收口任务内容(执行:工具执行,结果:object)->list|None:
            '按记下的或现查的上限收口工具可见内容'
            最大字节=获取内部数据(执行,'工具_任务.输出上限',None)
            if 最大字节 is None:
                最大字节=可见输出上限(上下文,执行)
            设置内部数据(执行,'工具_任务.输出上限',None)
            if 最大字节 is None:
                return None
            名=执行.工具名
            是否错误=结果['isError'] if isinstance(结果,dict) else 结果.isError
            if 名=='job_output' and (not 是否错误):
                值=结果['value']
                文本=值['text']
                正文=文本 if len(文本)>0 else '（没有新输出）'
                if 正文.endswith('\n'):
                    内容=正文[0:-1]
                else:
                    内容=正文
                后缀='\n'+状态行(值['job'])
                内容块=结果['content'] if 'content' in 结果 else None
                if 单文本原文(内容块)==(内容+后缀):
                    return [{'type':'text','text':后缀适配(内容,后缀,最大字节,'\n[output truncated]')}]
            return 有界单文本(结果['content'] if 'content' in 结果 else None,最大字节)
        #挂上控制器，并写入后台任务的系统提示
        上下文.jobs.挂接控制器('tool-jobs')
        段顺序=上下文.systemPrompt.获取段落顺序('TOOL_JOBS')
        上下文.systemPrompt.段落({
            'name':'tool:jobs',
            'order':段顺序,
            'text':'跟踪你启动的每一个后台任务 id。任务结束时你会在会话内收到通知——不要忙等或对某一个任务睡眠；继续做相互独立的步骤，不要重复正在运行的任务的工作。给出最终回答之前，用 job_output 收集每一个仍然相关的任务（只有当你确实被它挡住时才把 wait 设为 true），并用 job_kill 停掉已经不再重要的任务。',
        })
        #未收集的完成按投递方式送给所属智能体
        模型已杀=set()
        def 收结算(事件:任务事件):
            '把未收集的完成投递给所属智能体'
            #removed 只清记账；其余非 settled 直接忽略
            if 事件.种类=='removed':
                模型已杀.discard(事件.任务.标识)
                return
            if 事件.种类!='settled':
                return
            #已送达、拆除中或没有所有者就不再投
            已送达=(事件.任务.标识 in 模型已杀) or 事件.已等待
            模型已杀.discard(事件.任务.标识)
            if 已送达 or 事件.起因=='teardown' or 事件.任务.所有者 is None:
                return
            智能体表=上下文.获取服务('agents',False)
            if 智能体表 is None:
                上下文.日志.警告('缺 agents，任务完成通知未注册')
                return
            所有者=智能体表.获取(事件.任务.所有者)
            if 所有者 is None:
                return
            消息=消息工具.创建用户消息({
                'content':[{'type':'text','text':适配完成通知(事件.任务)}],
                'source':{'kind':'tool-jobs','form':'notice','summary':完成摘要(事件.任务)},
            })
            #空闲且还有连续唤醒预算才后续，否则只注入
            if 投递=='wakeup' and 所有者.状态=='idle':
                if 唤醒预算 is None:
                    所有者.后续(消息)
                    return
                花掉的次数=获取内部数据(所有者,'工具_任务.花掉的唤醒',0)
                if 花掉的次数<唤醒预算:
                    设置内部数据(所有者,'工具_任务.花掉的唤醒',花掉的次数+1)
                    所有者.后续(消息)
                    return
            所有者.注入(消息)
        上下文.jobs.事件.订阅({'owners':'scope'},收结算)
        #登记 job_output：可选等待后再读增量
        def 渲染输出(_参数:object,结果值:dict)->list:
            '正文加状态行'
            文本=结果值['text']
            正文=文本 if len(文本)>0 else '（没有新输出）'
            分隔='' if 正文.endswith('\n') else '\n'
            return [{'type':'text','text':正文+分隔+状态行(结果值['job'])}]
        def 执行输出(参数:dict,执行:工具执行)->dict:
            '校验后可选等待，再读输出'
            标识=校验任务号(参数['job_id'])
            会话=调用方标识(执行)
            if 'wait' in 参数 and 参数['wait'] is True:
                超时毫秒=参数['timeout_ms'] if 'timeout_ms' in 参数 else None
                if 超时毫秒 is None:
                    超时毫秒=等待缺省
                超时=min(超时毫秒,等待上限)
                上下文.jobs.等待(标识,超时,会话)
            return 读取正文(上下文.jobs.读取(标识,会话))
        def 呈现输出(参数:dict)->dict:
            'job_output 待决卡片'
            return 呈现任务调用('读取后台任务 '+str(参数['job_id'])+' 的输出','read',参数['job_id'])
        公开任务必填=dict(公开任务模式)
        公开任务必填['required']=True
        上下文.tools.登记(工具定义工具.定义工具({
            'name':'job_output',
            'description':('读取一个后台任务。流式任务只返回上次读取之后的输出；'
                +'最终输出任务在结算后返回结果。每次响应都以 '
                +'`[status: ...]` 结尾。读取默认不阻塞，除非 `wait: true`，那时最多等到配置的上限。'),
            'parameters':{
                'job_id':{'type':'string','required':True,'description':'启动此后台工作的工具所返回的任务 id。'},
                'wait':{'type':'boolean','description':'阻塞到任务进入终态或超时。超时的等待返回 [status: running]，任务仍然存活。'},
                'timeout_ms':{'type':'number','description':'最长等待毫秒数（只在 wait: true 时有意义）。默认是配置的等待超时，并受配置的最大值限制。'},
            },
            'finalizeContent':收口任务内容,
            'output':{
                'schema':{
                    'type':'object',
                    'additionalProperties':False,
                    'properties':{
                        'text':{'type':'string','required':True},
                        'job':公开任务必填,
                    },
                },
                'render':渲染输出,
            },
            'execute':执行输出,
            'presentCall':呈现输出,
        }))
        #登记 job_list
        def 渲染列表(_参数:object,任务列表:list)->list:
            '空列表占位或一行一条'
            if len(任务列表)==0:
                文本='(no background jobs)'
            else:
                行列表=[]
                for 条 in 任务列表:
                    行列表.append(str(条['id'])+' ['+str(条['kind'])+'] '+str(条['status'])+' — '+str(条['label']))
                文本='\n'.join(行列表)
            return [{'type':'text','text':文本}]
        def 执行列表(_参数:object,执行:工具执行)->list:
            '列出可见任务并投影公开快照'
            任务列表=上下文.jobs.列出(调用方标识(执行))
            公开=[]
            for 条 in 任务列表:
                公开.append(公开任务(条))
            return 公开
        def 呈现列表(_参数:object=None)->dict:
            'job_list 待决卡片'
            return 呈现任务调用('列出后台任务','read')
        上下文.tools.登记(工具定义工具.定义工具({
            'name':'job_list',
            'description':'列出你的后台任务（运行中和已结束），包括它们的 id、种类和状态。',
            'parameters':{},
            'output':{
                'schema':{'type':'array','items':公开任务模式},
                'render':渲染列表,
            },
            'execute':执行列表,
            'presentCall':呈现列表,
        }))
        #登记 job_kill：只请求取消，不等工作停下
        def 渲染终止(_参数:object,结果值:dict)->list:
            '已结束或已请求取消文案'
            if 结果值['outcome']=='already-finished':
                文本='job '+str(结果值['job']['id'])+' had already finished '+状态行(结果值['job'])
            else:
                文本='requested cancellation of job '+str(结果值['job']['id'])
            return [{'type':'text','text':文本}]
        def 执行终止(参数:dict,执行:工具执行)->dict:
            '请求取消并返回非消费公开快照'
            标识=校验任务号(参数['job_id'])
            会话=调用方标识(执行)
            原因=参数['reason'] if 'reason' in 参数 else None
            结果=上下文.jobs.终止(标识,会话,原因)
            if 结果=='requested':
                模型已杀.add(标识)
            快照=公开任务(上下文.jobs.获取(标识,会话))
            结局='already-finished' if 结果=='already-finished' else 'cancellation-requested'
            return {'outcome':结局,'job':快照}
        def 呈现终止(参数:dict)->dict:
            'job_kill 待决卡片'
            return 呈现任务调用('终止后台任务 '+str(参数['job_id']),'execute',参数['job_id'])
        上下文.tools.登记(工具定义工具.定义工具({
            'name':'job_kill',
            'description':'按任务 id 请求取消一个正在运行的后台任务。立即返回；工作真正停下后，任务会以 killed 结算。',
            'parameters':{
                'job_id':{'type':'string','required':True,'description':'启动此后台工作的工具所返回的任务 id。'},
                'reason':{'type':'string','description':'可选的简短原因，记入日志并转给该任务。'},
            },
            'finalizeContent':收口任务内容,
            'output':{
                'schema':{
                    'type':'object',
                    'additionalProperties':False,
                    'properties':{
                        'outcome':{
                            'type':'string',
                            'required':True,
                            'enum':['cancellation-requested','already-finished'],
                        },
                        'job':公开任务必填,
                    },
                },
                'render':渲染终止,
            },
            'execute':执行终止,
            'presentCall':呈现终止,
        }))

default=工具_任务插件
