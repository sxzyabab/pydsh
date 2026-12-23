'面向模型的 bash 工具。任务挂接是登记后的任务号和读取器，晋升是前台超时后转入后台的那一次结果'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from collections.abc import Callable as 可调用
import math,os
from dataclasses import dataclass as 数据类,replace as 替换
from ...基础设施.通用工具 import 紧凑json编码
from ...依赖.cordis import 纤程状态
from ...依赖.schemastery import 布尔字段
from ...内核.工具 import 工具定义工具
from ..命令 import (
    托管环境前缀,
    前台结果,
    命令请求,
    一路输出,
    进程沙箱,
    晋升结果,
    后台结果,
    收成进程结果,
    构建进程源列表,
    拼接环增量,
    创建进程作业,
    解析退出状态,
    渲染前台结果 as 渲染结果,
    渲染晋升文本 as 渲染晋升,
    渲染任务读取文本 as 渲染任务读取,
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

__all__=['bash工具插件','配置']

配置={
    'enableRunInBackground':布尔字段(默认值=True),
    'promoteOnTimeout':布尔字段(默认值=True),
}
后台输出字段={
    'kind':{'type':'string','required':True,'const':'background'},
    'jobId':{'type':'string','required':True},
}

@数据类(frozen=True)
class 任务挂接:
    '登记后的任务号，以及取进程和取停止原因'
    编号:object
    取进程:object
    取停止原因:object

def 校验命令参数(参数:dict,生效模式:str|None=None):
    '已解析工具参数；重复当前沙箱模式时不再要求理由'
    #command 与 description 必须是非空字符串
    if len(参数['command'].strip())==0:
        raise 命令工具错误('非法 command：需要非空字符串')
    if len(参数['description'].strip())==0:
        raise 命令工具错误('非法 description：需要非空字符串')
    #timeoutMs 可省略，给出时必须是正的有限数
    超时=参数['timeoutMs'] if 'timeoutMs' in 参数 else None
    if 超时 is not None and (isinstance(超时,bool) or not isinstance(超时,(int,float)) or not math.isfinite(超时) or 超时<=0):
        raise 命令工具错误('非法 timeoutMs：需要正数，实际为 '+紧凑json编码(超时))
    #与当前模式相同不必再配对；空白理由当作没写
    权限=参数['sandbox_permissions'] if 'sandbox_permissions' in 参数 else None
    if 权限 is not None and 权限==生效模式:
        return
    理由=参数['justification'] if 'justification' in 参数 else None
    if 权限 is None and isinstance(理由,str) and 理由.strip()=='':
        理由=None
    校验升级参数(权限,理由)

def 拼命令描述(后台启用:bool,升级模式:list,晋升超时:bool)->str:
    '按组合拼面向模型的bash工具描述'
    #后台开关决定要不要告诉模型 job_output
    if 后台启用 is True:
        后台句='对长时间运行的命令设置 `run_in_background: true`：调用会立刻返回任务 id；用 `job_output` 读取输出，用 `job_kill` 停止。'
        if 晋升超时 is True:
            后台句=后台句+' 前台命令到达超时不会被杀死：它同样转入后台，返回任务 id 和到目前为止的输出。'
    else:
        后台句='不能后台执行；长时间运行的命令必须在超时内结束。'
    #基础段说明新鲜 shell、退出码、托管变量和沙箱拒绝标记
    基础=('执行一条 bash 命令（`bash -c`）并返回其 stdout/stderr。'
        +'每次调用都在新的 shell 里运行：调用之间不保留状态（cwd、变量、函数）——'
        +'请传 `workdir`，不要用 `cd`。非零退出会报告为 `[exit code: N]`。'
        +'当前 harness 环境事实通过托管的 `$'+托管环境前缀+'*` 变量暴露；需要时查看它们。'
        +'命令可能在文件沙箱下运行；被拦截的文件操作会报告为 `[sandbox: file access denied under <mode> mode]` —— 这是政策拒绝，不是命令本身的缺陷；不要换一种方式重试。'
        +'过长的输出会截成尾部；完整输出会存到文件，路径可用时会一并报告。'
        +后台句)
    #有可升级模式时才追加同轮重试的规则
    if len(升级模式)==0:
        return 基础
    return (基础+' 尝试一条沙箱可能拒绝的命令是安全且预期的：运行它并阅读'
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

def 呈现命令调用(参数:dict)->dict:
    """前台调用呈现为终端，后台启动呈现为通用卡片。
    两条路径标题都是命令；前台cwd传给桥去解析，后台描述留在卡片内容里
    """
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

def 呈现命令结果(参数:dict,结果:dict)->dict|None:
    '已完成前台输出呈现为终端；后台确认与执行错误用通用围栏输出，没有退出状态药丸'
    if 'content' not in 结果:
        return None
    内容=结果['content']
    if 内容 is None:
        return None
    内容块=内容[0] if len(内容)==1 else None
    if 内容块 is None or 内容块['type']!='text':
        return None
    原文=内容块['text']
    是后台=isinstance(参数,dict) and 参数.get('run_in_background') is True
    值=结果.get('value')
    是晋升=isinstance(值,dict) and 值.get('kind')=='promoted'
    if 是后台 or 是晋升 or 结果.get('isError') is True:
        return {'card':'generic','content':[{'type':'text','text':'```console\n'+原文.rstrip('\n')+'\n```'}]}
    解析=解析退出状态(原文)
    卡片={'card':'terminal','output':解析.正文}
    if 解析.信号 is not None:
        卡片['signal']=解析.信号
    elif 解析.退出码 is not None:
        卡片['exitCode']=解析.退出码
    return 卡片

def 解析工作目录(模型工作目录:str|None,当前目录:str|None)->str|None:
    '未给 workdir 时用当前目录；相对路径直接接在当前目录后面，不解析 ..'
    if 模型工作目录 is None:
        return 当前目录
    if 当前目录 is not None and (not os.path.isabs(模型工作目录)):
        return 当前目录+os.sep+模型工作目录
    return 模型工作目录

def 规范前台结果(结果:object)->前台结果:
    '执行器交出的进程结果，收成前台结果'
    return 前台结果(
        结果.退出码,结果.信号,结果.已超时,结果.已中止,结果.超时毫秒,
        结果.标准输出,结果.标准错误,结果.沙箱,
    )

class bash工具插件:
    '在 tools 服务上登记 bash；有隔离执行器时要求沙盒策略服务'
    依赖=['tools','shell','systemPrompt','shellEnv','workingDirectory']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '读部署开关并登记 bash，任务服务晚到再换成带任务的一版'
        上下文=自身.上下文
        配置值=自身.配置值
        if 配置值 is None:
            配置值={}
        后台启用=配置值['enableRunInBackground'] if 'enableRunInBackground' in 配置值 else True
        晋升超时=(配置值['promoteOnTimeout'] if 'promoteOnTimeout' in 配置值 else True) and 后台启用
        默认模式=上下文.shell.沙箱模式
        升级模式=[] if 默认模式 is None else list(升级目标)
        沙箱政策=None if 默认模式 is None else 上下文.获取服务('sandboxPolicy',False)
        if 默认模式 is not None and 沙箱政策 is None:
            raise 命令工具错误('tool-bash: 已挂载的 bash 执行器会隔离，但缺少 ctx.sandboxPolicy','TOOL_CONTEXT_UNAVAILABLE','ToolContextUnavailableError')
        def 解析沙箱政策(执行上下文:工具执行)->沙箱政策|None:
            '挂上隔离执行器时，解析本次调用的完整常驻政策'
            if 沙箱政策 is None:
                return None
            智能体=执行上下文.智能体
            return 沙箱政策.解析(政策解析请求(None if 智能体 is None else 智能体.session))
        def 审批沙箱升级(模式:str,理由:str,执行上下文:工具执行,常驻政策:沙箱政策)->str:
            '在执行前经审批服务解析沙箱升级请求'
            if len(升级模式)==0:
                raise 命令工具错误('本组合没有可升级的沙箱执行器，不能使用 sandbox_permissions')
            return 批准升级(
                {'requestedMode':模式,'justification':理由,'effectiveMode':常驻政策.模式,'subject':'command'},
                {
                    'approver':上下文.获取服务('approval',False),
                    'agent':执行上下文.智能体,
                    'callId':执行上下文.调用号,
                    'toolName':'bash',
                },
            )
        上下文.systemPrompt.段落({
            'name':'tool:bash',
            'order':上下文.systemPrompt.获取段落顺序('TOOL_BASH'),
            'text':'每次 bash 结果都要检查 [exit code: N] 标记；先查清失败再继续。',
        })
        def 做成命令工具(任务服务:object)->object:
            '按是否有任务注册表登记一种 bash'
            后台=任务服务 is not None
            晋升=后台 and 晋升超时
            def 启动任务(注册表:object,参数:dict,执行上下文:工具执行,规格:object)->任务挂接:
                '登记命令为任务；进程在 starter 内、准入之后才 spawn'
                活进程=None
                停止原因=None
                def 获取进程()->后台进程句柄|None:
                    '已派生的活进程'
                    return 活进程
                def 获取停止原因()->object:
                    '外部杀死的原因，没有则 None'
                    return 停止原因
                def 任务体(_句柄:object)->dict:
                    '准入后启动进程作业'
                    def 拉起()->后台进程句柄:
                        '准入后执行规格。沙箱失败在离开本工具前换成带码的结果'
                        nonlocal 活进程
                        try:
                            活进程=上下文.shell.执行(规格)
                        except 沙箱失败类型 as 错误:
                            收成沙箱失败(错误)
                        return 活进程
                    def 投影结局(后台进程:后台进程句柄)->dict:
                        '带升级模式映射任务结局。运行器没起来时换成带码的结果'
                        try:
                            return 收成进程结果(后台进程,升级模式)
                        except 沙箱失败类型 as 错误:
                            收成沙箱失败(错误)
                    钩子=创建进程作业(拉起,投影结局)
                    def 取消(原因:object=None):
                        '记下停因并终止进程'
                        nonlocal 停止原因
                        停止原因=原因
                        钩子['cancel'](原因)
                    return {'done':钩子['done'],'cancel':取消}
                启动参数={'kind':'bash','label':参数['command'],'output':构建进程源列表(获取进程),'run':任务体}
                智能体=执行上下文.智能体
                if 智能体 is not None:
                    启动参数['owner']=智能体.id
                编号=注册表.启动(启动参数)
                return 任务挂接(编号,获取进程,获取停止原因)
            def 等待任务(注册表:object,任务挂接:任务挂接,执行上下文:工具执行,规格:object)->前台结果|晋升结果:
                '阻塞到前台命令结束、超时晋升，或调用被取消'
                智能体=执行上下文.智能体
                所有者=None if 智能体 is None else 智能体.id
                超时毫秒=规格.超时毫秒
                视图=注册表.等待(任务挂接.编号,超时毫秒,所有者)#当前线程拿到任务快照
                #进程还没派生就按前台超时交一份空结果
                if (视图['status']=='running' or 视图['status']=='stopping') and 任务挂接.取进程() is None:
                    空前台=前台结果(
                        None,None,True,False,超时毫秒,
                        一路输出('',False),
                        一路输出('',False),
                    )
                    if 规格.沙箱政策 is not None:
                        空前台=替换(空前台,沙箱=进程沙箱(规格.沙箱政策.模式,False))
                    return 空前台
                #仍在跑则晋升，输出用任务环里已有的增量
                if 视图['status']=='running' or 视图['status']=='stopping':
                    任务读取=注册表.读取(任务挂接.编号,所有者)
                    溢出=任务读取['job']['output'].get('spillPaths') if isinstance(任务读取.get('job'),dict) and isinstance(任务读取['job'].get('output'),dict) else []
                    if 溢出 is None:
                        溢出=[]
                    当前进程=任务挂接.取进程()
                    return 晋升结果(
                        任务挂接.编号,
                        超时毫秒,
                        渲染任务读取(拼接环增量(任务读取['chunks']),任务读取['lossy'],溢出,None if 当前进程 is None else 当前进程.沙箱,升级模式),
                    )
                #已经结束就卸下任务，再投影成前台结果
                注册表.移除(任务挂接.编号,所有者)
                进程=任务挂接.取进程()
                if 进程 is None:
                    raise 命令工具错误(视图['detail'],'TOOL_ERROR','ToolError')
                收成=规范前台结果(进程.结果())
                停止原因值=任务挂接.取停止原因()
                if 停止原因值 is not None:
                    收成=替换(收成,已停止=停止原因值)
                return 收成
            def 渲染(参数:dict,值:dict)->list:
                '按种类渲染。值是工具系统存下的原键字典'
                if 值['kind']=='background':
                    文本='已启动后台任务 '+str(值['jobId'])
                elif 值['kind']=='promoted':
                    文本=渲染晋升(晋升结果(值['jobId'],值['timeoutMs'],值['output']))
                else:
                    文本=渲染结果(前台结果.从原始(值),升级模式)
                return [{'type':'text','text':文本}]
            def 呈现元数据(_参数:dict,值:dict)->dict:
                '回放当前目录'
                return {'cwd':值.get('cwd')}
            def 执行(参数:dict,执行上下文:工具执行)->dict:
                '校验后前台等待或后台登记。沙箱领域失败换成工具结果上的码'
                try:
                    #先解析常驻政策，配对通过后才可能走升级审批
                    常驻政策=解析沙箱政策(执行上下文)
                    校验命令参数(参数,None if 常驻政策 is None else 常驻政策.模式)
                    if ('sandbox_permissions' in 参数 and 参数['sandbox_permissions'] is not None and
                            'justification' in 参数 and 参数['justification'] is not None):
                        批准模式=审批沙箱升级(参数['sandbox_permissions'],参数['justification'],执行上下文,常驻政策)
                    else:
                        批准模式=None
                    if 批准模式 is None:
                        政策=常驻政策
                    else:
                        政策=替换(常驻政策,模式=批准模式)
                    #工作目录和托管环境放进请求，批准模式盖到政策上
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
                    #显式后台立刻登记；能晋升就等，否则前台执行
                    if 'run_in_background' in 参数 and 参数['run_in_background'] is True:
                        if 后台启用 is not True:
                            raise 命令工具错误('run_in_background 已对本部署关闭（enableRunInBackground: false）')
                        if 任务服务 is None:
                            raise 命令工具错误('后台任务不可用：请加载 @deepseek-ai/dsh-jobs 与 @deepseek-ai/dsh-tool-jobs')
                        请求=命令请求(
                            参数['command'],工作目录,超时毫秒,None,政策,'none',None,None,
                            上下文.shellEnv.收集(执行上下文),
                        )
                        return 后台结果(启动任务(任务服务,参数,执行上下文,上下文.shell.解析(请求)).编号).转字典()
                    if 任务服务 is not None and 晋升:
                        规格=上下文.shell.解析(命令请求(
                            参数['command'],工作目录,超时毫秒,None,政策,'none',None,None,
                            上下文.shellEnv.收集(执行上下文),
                        ))
                        任务挂接=None
                        try:
                            任务挂接=启动任务(任务服务,参数,执行上下文,规格)
                        except BaseException as 错误:
                            上下文.日志.警告('bash：任务登记被拒绝，改为在前台运行并在超时后杀死：'+str(错误))
                        if 任务挂接 is not None:
                            return 等待任务(任务服务,任务挂接,执行上下文,规格).转字典()
                    句柄=上下文.shell.执行(上下文.shell.解析(请求))
                    结果=句柄.结果()
                    return 规范前台结果(结果).转字典()
                except 沙箱失败类型 as 错误:
                    收成沙箱失败(错误)
            #晋升时超时说明改成转入后台，否则写明到期杀死
            超时说明=('超时毫秒数。执行器会套用配置的默认值与上限；到期时命令转入后台成为任务，而不是被杀死。'
                if 晋升 else '超时毫秒数。执行器会套用配置的默认值与上限，到期时杀死该命令。')
            #command、description、timeoutMs、workdir 始终给模型
            参数表={
                'command':{'type':'string','required':True,'description':'要执行的 bash 命令。'},
                'description':{
                    'type':'string',
                    'required':True,
                    'description':('用主动语态写清这条命令做什么，'
                        +'5-10 个词（显示在界面上）。示例："ls" → "列出当前目录的文件"；'
                        +'"git status" → "显示工作区状态"；"npm install" → "安装包依赖"。'),
                },
                'timeoutMs':{'type':'number','description':超时说明},
                'workdir':{'type':'string','description':'本命令的工作目录。默认是会话工作区；相对路径相对它解析。'},
            }
            #开了后台或有升级目标时才多出对应参数
            if 后台:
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
            #结果是后台、晋升或前台三种之一
            晋升字段={
                'kind':{'type':'string','required':True,'const':'promoted'},
                'jobId':{'type':'string','required':True},
                'timeoutMs':{'type':'number','required':True},
                'output':{'type':'string','required':True},
            }
            前台字段={
                'kind':{'type':'string','required':True,'const':'foreground'},
                'exitCode':{'required':True,'oneOf':[{'type':'integer'},{'type':'null'}]},
                'signal':{'required':True,'oneOf':[{'type':'string'},{'type':'null'}]},
                'timedOut':{'type':'boolean','required':True},
                'aborted':{'type':'boolean','required':True},
                'stopped':{'type':'string'},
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
            }
            return 工具定义工具.定义工具({
                'name':'bash',
                'description':拼命令描述(后台,升级模式,晋升),
                'parameters':参数表,
                'output':{
                    'schema':{
                        'oneOf':[
                            {'type':'object','additionalProperties':False,'properties':后台输出字段},
                            {'type':'object','additionalProperties':False,'properties':晋升字段},
                            {'type':'object','additionalProperties':False,'properties':前台字段},
                        ],
                    },
                    'render':渲染,
                    'presentationMeta':呈现元数据,
                },
                'execute':执行,
                'presentCall':呈现命令调用,
                'presentResult':呈现命令结果,
            })
        if 后台启用 is not True:
            上下文.tools.登记(做成命令工具(None))
            return
        仅前台=None if 上下文.获取服务('jobs',False) is not None else 上下文.tools.登记(做成命令工具(None))
        def 接线任务(子上下文:上下文):
            '任务注册表在场时换成带任务的 bash'
            nonlocal 仅前台
            if 仅前台 is not None:
                仅前台()
                仅前台=None
            拆除=上下文.tools.登记(做成命令工具(子上下文.jobs))
            def 挂拆()->可调用:
                '注册表卸下且本插件仍活则回到仅前台'
                def 拆除器():
                    '卸任务版，必要时再挂仅前台'
                    nonlocal 仅前台
                    拆除()
                    if 上下文.纤程.状态==纤程状态.已激活:
                        仅前台=上下文.tools.登记(做成命令工具(None))
                return 拆除器
            子上下文.副作用(挂拆)
        上下文.依赖启动(['jobs'],接线任务)

default=bash工具插件
