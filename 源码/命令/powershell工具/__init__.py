'面向模型的 PowerShell 消费方。后台进程交给任务收集器，沙箱升级是批准后盖到常驻政策上的更宽模式'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import math,os
from dataclasses import replace as 替换
from ...基础设施.通用工具 import 紧凑json编码
from ...依赖.schemastery import 布尔字段
from ...内核.工具 import 工具定义工具
from ..命令 import (
    解析退出状态,前台结果,后台结果,渲染前台结果,命令请求,
    收成进程结果,创建进程作业,构建进程源列表,
)
from ...沙盒.沙盒策略 import 政策解析请求
from ...沙盒.沙盒 import (
    升级目标,
    批准升级,
    校验升级参数,
)
from .异常 import 命令工具错误,收成沙箱失败,沙箱失败类型
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行
    from ...沙盒.沙盒策略 import 沙箱政策
    from ..命令 import 后台进程句柄

__all__=['powershell工具插件','配置']

配置={
    'enableRunInBackground':布尔字段(默认值=True),
}
后台输出字段={
    'kind':{'type':'string','required':True,'const':'background'},
    'jobId':{'type':'string','required':True},
}

def 校验命令参数(参数:dict):
    '已解析工具参数；校验 ParameterSchemaSpec 没有的值约束'
    #command 与 description 必须是非空字符串
    if len(参数['command'].strip())==0:
        raise 命令工具错误('非法 command：需要非空字符串')
    if len(参数['description'].strip())==0:
        raise 命令工具错误('非法 description：需要非空字符串')
    #timeoutMs 可省略，给出时必须是正的有限数
    超时=参数['timeoutMs'] if 'timeoutMs' in 参数 else None
    if 超时 is not None and (isinstance(超时,bool) or not isinstance(超时,(int,float)) or not math.isfinite(超时) or 超时<=0):
        raise 命令工具错误('非法 timeoutMs：需要正数，实际为 '+紧凑json编码(超时))
    校验升级参数(参数['sandbox_permissions'] if 'sandbox_permissions' in 参数 else None,参数['justification'] if 'justification' in 参数 else None)

def 拼命令描述(启用后台:bool,升级模式:list)->str:
    '按组合拼面向模型的 pwsh 工具描述；升级目标非空时追加 Windows 沙箱语言模式与同轮升级指引'
    #后台开关决定要不要告诉模型 job_output
    if 启用后台 is True:
        后台段='对长时间运行的命令设置 `run_in_background: true`：调用会立刻返回任务 id；用 `job_output` 读取输出，用 `job_kill` 停止。'
    else:
        后台段='不能后台执行；长时间运行的命令必须在超时内结束。'
    #基础段说明新鲜进程、Windows 路径，以及强杀时的退出码 1
    基础=('执行一条 PowerShell 命令（`pwsh -Command`）并返回其 stdout/stderr。'
        +'每次调用都在新的 pwsh 进程里运行：调用之间不保留状态（cwd、变量、函数）——'
        +'请传 `workdir`，不要用 `cd`。路径使用 Windows 原生形式（`C:\\...`）；用 `$env:NAME` 读取环境'
        +'变量。非零退出会报告为 `[exit code: N]`。'
        +'当前 harness 环境事实通过托管的 `$env:DSH_*` 变量暴露；需要时查看它们。'
        +'命令可能在文件沙箱下运行；被拦截的文件操作会报告为 `[sandbox: file access denied under <mode> mode]` —— 这是政策拒绝，不是命令本身的缺陷；不要换一种方式重试。'
        +'过长的输出会截成尾部；完整输出会存到文件，路径可用时会一并报告。'
        +'在 Windows 上，被强制结束的命令以 `[exit code: 1]` 收场，且没有信号标记 —— 把它当作中断，而不是命令失败。'
        +后台段)
    #有升级目标时才写 ConstrainedLanguage 和同轮重试
    if len(升级模式)==0:
        return 基础
    return (基础
        +' 在 Windows 沙箱下，只读 pwsh 运行在 PowerShell ConstrainedLanguage 模式，而'
        +'workspace-write 保持 FullLanguage，除非宿主政策另有规定。在只读模式下，优先使用 cmdlet 和核心类型（`[string]`、`[datetime]`、`[regex]`、`[guid]`）；'
        +'.NET 静态调用（`[System.IO.*]::`、`[math]::`）、`Add-Type`、COM 对象和反射会'
        +'以 "only core types" 错误失败。`-f` 格式化、属性访问和核心 cmdlet 可用。'
        +"在两种受限模式下，程序都不能打开命名管道，因此通过管道 stdio 捕获另一个"
        +"程序输出的命令（Node.js `child_process.spawn`/`exec` 且默认"
        +"`stdio: 'pipe'`）会以 EPERM 失败，而 `stdio: 'inherit'` 与 `stdio: 'ignore'` 的启动"
        +"可以工作，PowerShell 自己的管道不受影响。该 EPERM 是文档化的边界："
        +'不要换一种方式重试该命令 —— 把同一条命令升级一次，或改写成'
        +'不去捕获输出。'
        +'尝试一条沙箱可能拒绝的命令是安全且预期的：运行它并阅读'
        +'标记，不要事先假定会被拒绝。当命令被拒绝且更宽的模式能让它'
        +'成功时，在同一轮立刻升级 —— 这是对拒绝的唯一允许例外：用'
        +'`sandbox_permissions`（够用的最窄更宽模式）把完全相同的命令重试一次，'
        +'并加上一句 `justification`。不要先绕到对话里请求许可 ——'
        +'那次重试拉起的审批提示就是用户同意的方式。如果会话声明审批'
        +'提示已禁用，则没有例外：拒绝即最终 —— 不要设置 `sandbox_permissions`。'
        +'禁止投机升级：请求必须基于一次真实拒绝 —— 通常就是这条命令'
        +'刚刚碰到的；只有本会话已经拒绝过同一访问时，才可以事先升级。'
        +'被拒绝的升级对该命令是最终的 —— 停下来说明，不要绕过'
        +'它 —— 但这不禁止之后尝试或升级其他命令。')

def 解析工作目录(模型工作目录:str|None,当前目录:str|None)->str|None:
    '未给 workdir 时用当前目录；相对路径按当前目录收成绝对路径'
    if 模型工作目录 is None:
        return 当前目录
    if 当前目录 is not None and (not os.path.isabs(模型工作目录)):
        return os.path.normpath(os.path.join(当前目录,模型工作目录))
    return 模型工作目录

def 规范前台结果(结果:object)->前台结果:
    '执行器交出的进程结果，收成前台结果'
    return 前台结果(
        结果.退出码,结果.信号,结果.已超时,结果.已中止,结果.超时毫秒,
        结果.标准输出,结果.标准错误,结果.沙箱,
    )

class powershell工具插件:
    '注册面向模型的 pwsh 工具、系统提示词段落，以及按组合广告的后台/升级参数面'
    依赖=['tools','shell','systemPrompt','shellEnv','workingDirectory']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '读部署开关，登记 pwsh 工具和系统提示词'
        上下文=自身.上下文
        配置值=自身.配置值
        if 配置值 is None:
            配置值={}
        #部署开关和执行器是否隔离，决定后台参数和升级目标
        启用后台=配置值['enableRunInBackground'] if 'enableRunInBackground' in 配置值 else True
        默认模式=上下文.shell.沙箱模式
        升级模式=[] if 默认模式 is None else list(升级目标)
        沙箱政策服务=None if 默认模式 is None else 上下文.获取服务('sandboxPolicy',False)
        if 默认模式 is not None and 沙箱政策服务 is None:
            raise 命令工具错误('tool-pwsh：已挂载的 bash 执行器会隔离，但缺少 ctx.sandboxPolicy','TOOL_CONTEXT_UNAVAILABLE','ToolContextUnavailableError')
        def 解析沙箱政策(执行:工具执行)->沙箱政策|None:
            '挂上隔离执行器时，解析本次调用的完整常驻政策'
            if 沙箱政策服务 is None:
                return None
            智能体=执行.智能体
            return 沙箱政策服务.解析(政策解析请求(None if 智能体 is None else 智能体.session))
        def 审批沙箱升级(模式:str,理由:str,执行:工具执行,常驻政策:沙箱政策)->str:
            '在任何东西执行之前，经审批层解析沙箱升级请求'
            if len(升级模式)==0:
                raise 命令工具错误('本组合没有可升级的沙箱执行器，不能使用 sandbox_permissions')
            return 批准升级(
                {'requestedMode':模式,'justification':理由,'effectiveMode':常驻政策.模式,'subject':'command'},
                {
                    'approver':上下文.获取服务('approval',False),
                    'agent':执行.智能体,
                    'callId':执行.调用号,
                    'toolName':'pwsh',
                },
            )
        #系统提示词提醒非零退出，以及 Windows 上退出码 1 表示被杀死
        上下文.systemPrompt.段落({
            'name':'tool:pwsh',
            'order':上下文.systemPrompt.获取段落顺序('TOOL_PWSH'),
            'text':('非零退出会报告为 `[exit code: N]` 标记；先查清失败再继续。'
                +'在 Windows 上，被杀死的进程以 `[exit code: 1]` 收场，且没有信号标记；把中断之后单独出现的退出码 1 当作终止，而不是命令失败。'),
        })
        #基础参数始终给模型，后台和升级按组合才出现
        参数表={
            'command':{'type':'string','required':True,'description':'要执行的 PowerShell 命令。'},
            'description':{
                'type':'string',
                'required':True,
                'description':('用主动语态写清这条命令做什么，'
                    +'5-10 个词（显示在界面上）。示例："ls" → "列出当前目录的文件"；'
                    +'"git status" → "显示工作区状态"；"Get-Process" → "列出正在运行的进程"。'),
            },
            'timeoutMs':{'type':'number','description':'超时毫秒数。执行器会套用配置的默认值与上限，到期时杀死该命令。'},
            'workdir':{'type':'string','description':'本命令的工作目录。默认是会话工作区；相对路径相对它解析。'},
        }
        if 启用后台 is True:
            参数表['run_in_background']={'type':'boolean','description':'在后台运行并立刻返回任务 id（用 job_output 收集，用 job_kill 停止）。不应用超时。'}
        if len(升级模式)>0:
            参数表['sandbox_permissions']={
                'type':'string',
                'enum':list(升级模式),
                'description':'本命令需要的更宽沙箱模式。仅可作为沙箱刚刚拒绝的命令的一次性重试；需要 justification 和用户批准。',
            }
            参数表['justification']={
                'type':'string',
                'description':'与 sandbox_permissions 一起必填：给用户的一句话，说明为什么这条命令需要更宽的访问。',
            }
        def 渲染(参数:dict,值:dict)->list:
            '后台只报任务号；前台渲染运行结果。值是工具系统存下的原键字典'
            if 值['kind']=='background':
                文本='已启动后台任务 '+str(值['jobId'])
            else:
                文本=渲染前台结果(前台结果.从原始(值),升级模式)
            return [{'type':'text','text':文本}]
        def 呈现元数据(_参数:dict,值:dict)->dict:
            '回放当前目录'
            return {'cwd':值.get('cwd')}
        def 执行(参数:dict,执行上下文:工具执行)->dict:
            '校验后前台运行或登记后台任务。沙箱领域失败换成工具结果上的码'
            try:
                #先校验，再解析政策；两边都给了才走升级审批
                校验命令参数(参数)
                常驻政策=解析沙箱政策(执行上下文)
                if ('sandbox_permissions' in 参数 and 参数['sandbox_permissions'] is not None and
                        'justification' in 参数 and 参数['justification'] is not None):
                    批准模式=审批沙箱升级(参数['sandbox_permissions'],参数['justification'],执行上下文,常驻政策)
                else:
                    批准模式=None
                if 批准模式 is None:
                    政策=常驻政策
                else:
                    政策=替换(常驻政策,模式=批准模式)
                #工作目录、托管环境和政策放进请求
                智能体=执行上下文.智能体
                if 智能体 is None:
                    会话目录=None
                else:
                    会话目录=上下文.workingDirectory.确保目录(智能体)
                工作目录=解析工作目录(参数['workdir'] if 'workdir' in 参数 else None,会话目录)
                超时毫秒=参数['timeoutMs'] if 'timeoutMs' in 参数 and 参数['timeoutMs'] is not None else None
                请求=命令请求(
                    参数['command'],工作目录,超时毫秒,None,政策,None,None,None,
                    上下文.shellEnv.收集(执行上下文),
                )
                #要后台就等任务服务启动，否则前台运行
                if 'run_in_background' in 参数 and 参数['run_in_background'] is True:
                    if 启用后台 is not True:
                        raise 命令工具错误('run_in_background 已对本部署关闭（enableRunInBackground: false）')
                    任务服务=上下文.获取服务('jobs',False)
                    if 任务服务 is None:
                        raise 命令工具错误('后台任务不可用：请加载 @deepseek-ai/dsh-jobs 与 @deepseek-ai/dsh-tool-jobs')
                    进程盒={'进程':None}
                    def 获取进程()->后台进程句柄|None:
                        '后台任务拉取当前进程的收集流'
                        return 进程盒['进程']
                    def 拉起()->后台进程句柄:
                        '准入后启动。沙箱失败在离开本工具前换成带码的结果'
                        try:
                            进程盒['进程']=上下文.shell.启动(上下文.shell.解析(请求))
                            return 进程盒['进程']
                        except 沙箱失败类型 as 错误:
                            收成沙箱失败(错误)
                    def 投影(后台进程:后台进程句柄)->dict:
                        '映射为任务结局。运行器没起来时换成带码的结果'
                        try:
                            return 收成进程结果(后台进程,升级模式)
                        except 沙箱失败类型 as 错误:
                            收成沙箱失败(错误)
                    def 任务体(_句柄:object)->dict:
                        '准入后把 pwsh 进程交给进程作业'
                        return 创建进程作业(拉起,投影)
                    启动参数={
                        'kind':'pwsh',
                        'label':参数['command'],
                        'output':构建进程源列表(获取进程),
                        'run':任务体,
                    }
                    智能体=执行上下文.智能体
                    if 智能体 is not None:
                        启动参数['owner']=智能体.id
                    编号=任务服务.启动(启动参数)
                    return 后台结果(编号).转字典()
                结果=上下文.shell.运行(上下文.shell.解析(请求))
                return 规范前台结果(结果).转字典()
            except 沙箱失败类型 as 错误:
                收成沙箱失败(错误)
        def 呈现调用(参数:dict)->dict:
            '后台确认不带终端退出状态；通用卡片镜像 bash 工具的后台呈现'
            if 'run_in_background' in 参数 and 参数['run_in_background'] is True:
                return {
                    'card':'generic',
                    'title':参数['command'],
                    'kind':'execute',
                    'rawInput':参数['command'],
                    'content':[{'type':'text','text':参数['description']}],
                }
            卡片={
                'card':'terminal',
                'title':参数['command'],
                'description':参数['description'],
            }
            if 'workdir' in 参数 and 参数['workdir'] is not None:
                卡片['cwd']=参数['workdir']
            return 卡片
        def 呈现结果(参数:dict,结果:dict)->dict|None:
            '已完成前台输出呈现为终端；后台确认与执行错误用通用围栏输出'
            if 'content' not in 结果:
                return None
            内容=结果['content']
            if 内容 is None or len(内容)!=1:
                return None
            内容块=内容[0]
            if 内容块['type']!='text':
                return None
            原文=内容块['text']
            是后台='run_in_background' in 参数 and 参数['run_in_background'] is True
            if 是后台 is True or ('isError' in 结果 and 结果['isError'] is True):
                去尾=原文.rstrip('\n') if isinstance(原文,str) else ''
                return {'card':'generic','content':[{'type':'text','text':'```console\n'+去尾+'\n```'}]}
            解析=解析退出状态(原文)
            卡片={'card':'terminal','output':解析.正文}
            if 解析.信号 is not None:
                卡片['signal']=解析.信号
            elif 解析.退出码 is not None:
                卡片['exitCode']=解析.退出码
            return 卡片
        #输出是后台任务号或前台结果二选一
        上下文.tools.登记(工具定义工具.定义工具({
            'name':'pwsh',
            'description':拼命令描述(启用后台,升级模式),
            'parameters':参数表,
            'output':{
                'schema':{
                    'oneOf':[
                        {
                            'type':'object',
                            'additionalProperties':False,
                            'properties':后台输出字段,
                        },
                        {
                            'type':'object',
                            'additionalProperties':False,
                            'properties':{
                                'kind':{'type':'string','required':True,'const':'foreground'},
                                'exitCode':{'required':True,'oneOf':[{'type':'integer'},{'type':'null'}]},
                                'signal':{'required':True,'oneOf':[{'type':'string'},{'type':'null'}]},
                                'timedOut':{'type':'boolean','required':True},
                                'aborted':{'type':'boolean','required':True},
                                'timeoutMs':{'type':'number','required':True},
                                'stdout':{
                                    'type':'object',
                                    'additionalProperties':False,
                                    'required':True,
                                    'properties':{
                                        'text':{'type':'string','required':True},
                                        'truncated':{'type':'boolean','required':True},
                                        'spillPath':{'type':'string'},
                                    },
                                },
                                'stderr':{
                                    'type':'object',
                                    'additionalProperties':False,
                                    'required':True,
                                    'properties':{
                                        'text':{'type':'string','required':True},
                                        'truncated':{'type':'boolean','required':True},
                                        'spillPath':{'type':'string'},
                                    },
                                },
                                'sandbox':{
                                    'type':'object',
                                    'additionalProperties':False,
                                    'properties':{
                                        'mode':{'type':'string','required':True},
                                        'denied':{'type':'boolean','required':True},
                                        'enforcement':{'type':'string'},
                                        'runnerFailed':{'type':'boolean'},
                                    },
                                },
                            },
                        },
                    ],
                },
                'render':渲染,
                'presentationMeta':呈现元数据,
            },
            'execute':执行,
            'presentCall':呈现调用,
            'presentResult':呈现结果,
        }))

default=powershell工具插件