'面向模型的 `workflow` 工具：运行一份向外扇出子智能体的 JavaScript 编排脚本，并返回脚本的最终值'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import json
from dataclasses import dataclass as 数据类
from ...内核.工具 import 工具定义工具
from ...基础设施.通用工具 import 截断utf8字节,utf8字节数
from ..工作流 import 渲染监听错误,工作流启动请求,工作流错误
from . import 异常,类型,记录
from .记录 import 工作流记录镜像
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话
    from ...内核.工具 import 工具执行
    from ...后台任务.后台任务 import 任务注册表
    from ..工作流 import (
        工作流结果,工作流运行身份,工作流智能体信息,工作流智能体结束信息,
    )

__all__=[#仅中文公开名；Cordis 英文槽不入表
    '工具_工作流插件','配置','描述','工作流工具配置',
    '工作流记录器','工作流记录镜像','呈现工作流调用','呈现工作流结果','停止原因错误',
    '渲染结果','工作流工具错误',
]

@数据类(frozen=True)
class 工作流工具配置:
    '面向模型的工具名、结果字节上限，以及是否允许后台跑'
    工具名:str
    最大结果字节:int
    允许后台:bool

class 工作流工具配置模式:
    '缺省是 workflow、50000 字节、允许后台'
    def 校验数据(自身,数据:dict|None)->工作流工具配置:
        '缺省当空对象。工具名必须是字符串，上限必须是正整数'
        if 数据 is None:
            数据={}
        if type(数据) is not dict:
            raise TypeError('tool-workflow：配置必须是对象')
        工具名=数据['toolName'] if 'toolName' in 数据 and 数据['toolName'] is not None else 'workflow'
        最大字节=数据['maxResultChars'] if 'maxResultChars' in 数据 and 数据['maxResultChars'] is not None else 50_000
        允许后台=数据['enableRunInBackground'] if 'enableRunInBackground' in 数据 and 数据['enableRunInBackground'] is not None else True
        if not isinstance(工具名,str) or 工具名=='':
            raise TypeError('tool-workflow：toolName 必须是非空字符串')
        if isinstance(最大字节,bool) or not isinstance(最大字节,int) or 最大字节<1:
            raise TypeError('tool-workflow：maxResultChars 必须是正整数')
        if not isinstance(允许后台,bool):
            raise TypeError('tool-workflow：enableRunInBackground 必须是布尔')
        return 工作流工具配置(工具名,最大字节,允许后台)

配置=工作流工具配置模式()

from .异常 import 工作流工具错误,收成工作流失败
from .类型 import (
    工具工作流运行开始数据,
    工具工作流智能体开始数据,
    工具工作流智能体结束数据,
    工具工作流运行结束数据,
)

# 脚本编写约定，嵌在工具描述里。这就是面向模型的规格：meta 块、钩子及其精确语义、以及受支持的模式子集。字面量保持原文。
描述=(
    '运行一段 JavaScript 工作流脚本，大规模编排子智能体。用于把工作扇出到许多相互独立的部分——对许多文件做审计、一次迁移、多角度研究、对发现做对抗核验——此时你把编排写成脚本，而不是一轮一轮地委派。\n\n'
    +'工作流的身份放在 `meta` 参数里，以 JSON 给出：必填字符串 `name`（短 kebab-case）和 `description`，可选字符串 `whenToUse` 和数组 `phases`（`{title, detail?, provider?, model?}`）。`script` 参数只能是纯 JavaScript 正文（不是 TypeScript，也不要 `export const meta` 语句——meta 是参数，不是代码），以顶层 await 运行；以 `return <value>` 结束——该值必须可 JSON 序列化，并作为本工具的结果。\n\n'
    +'脚本体内钩子：\n'
    +'- `agent(prompt, opts?): Promise<any>` — 把一个子智能体跑到结束。没有 `opts.schema` 时解析为子体的最终文本；有 `opts.schema`（以对象为根的 JSON Schema，只能使用 type/properties/required/additionalProperties/items/enum/const/oneOf——不要 pattern/format/数值界限）时解析为校验后的对象。子体失败时解析为 `null`（用 `.filter(Boolean)` 过滤）。其他 opts：`label`（展示）、`phase`（进度分组），以及相互独立的 `provider`/`model` LLM 目标覆盖（可以只给其中一个）。其余任何项（`effort`/`isolation`/`agentType`）都会被明确拒绝。\n'
    +'- `pipeline(items, ...stages): Promise<any[]>` — 让每个条目独立穿过各阶段，阶段之间没有屏障（多阶段工作优先用这个）。每个阶段接收 `(prev, item, index)`。普通阶段抛错会把该条目降为 `null` 并跳过它剩余的阶段。\n'
    +'- `parallel(thunks): Promise<any[]>` — 并发运行零参数函数并等待全部完成（一道屏障；仅当某一阶段确实需要把先前全部结果放在一起时才用）。抛错的 thunk 解析为 `null`。\n'
    +'- `phase(title)` — 开始一个进度阶段；`log(message)` — 叙述进度；`args` — 本次工具调用的 `args` 输入，原样。\n\n'
    +'误用钩子（错误参数、未知选项、不支持的 schema、触达上限）抛出的错误始终会杀死脚本——它们绝不会化成单条的 `null`。\n\n'
    +'约束：并发数和智能体总数上限生效；不提供文件系统、网络、定时器或 Node.js API——智能体干活，脚本只负责协调。'
)
前台收尾=' 这次运行在前台执行：整个脚本结束时本次调用才返回。'
后台收尾=' 默认在前台执行：整个脚本结束时本次调用才返回。长时间运行请设 `run_in_background: true`：调用会立刻返回任务 id，运行在后台继续编排，返回值随任务完成通知到达（用 `job_output` 查看，用 `job_kill` 停止）。'

class 工作流记录器:
    '把顶层运行投影进父会话。写失败就停掉这一次的记录，不影响工具'
    def __init__(自身,上下文:上下文):
        '订上成员起止'
        自身.上下文=上下文
        自身.活跃={}
        上下文.监听('workflow/agent-start',自身._智能体开始)
        上下文.监听('workflow/agent-end',自身._智能体结束)

    def _追加(自身,会话:会话,类型:str,数据:dict)->bool:
        '成功才继续记这次运行'
        try:
            会话.追加(类型,数据)
            return True
        except Exception as 错误:
            自身.上下文.日志.警告('tool-workflow：'+类型+' 追加失败后已停用耐久记录：'+渲染监听错误(错误))
            return False

    def _智能体开始(自身,信息:工作流运行身份,智能体:工作流智能体信息,*其余:object):
        '成员开始写进会话日志'
        会话=自身.活跃[信息.标识] if 信息.标识 in 自身.活跃 else None
        if 会话 is None:
            return
        记录=工具工作流智能体开始数据(信息.标识,智能体.序号,智能体.标签,智能体.子标识,智能体.阶段)
        if 自身._追加(会话,'tool-workflow/agent-start',记录.转字典()) is False:
            自身.活跃.pop(信息.标识,None)

    def _智能体结束(自身,信息:工作流运行身份,智能体:工作流智能体结束信息,*其余:object):
        '成员结束写进会话日志'
        会话=自身.活跃[信息.标识] if 信息.标识 in 自身.活跃 else None
        if 会话 is None:
            return
        记录=工具工作流智能体结束数据(信息.标识,智能体.序号,智能体.结局)
        if 自身._追加(会话,'tool-workflow/agent-end',记录.转字典()) is False:
            自身.活跃.pop(信息.标识,None)

    def 开始(自身,会话:会话,运行:object):
        '先写下运行开始，成功才跟踪'
        记录=工具工作流运行开始数据(运行.id,运行.meta.名称)
        if 自身._追加(会话,'tool-workflow/run-start',记录.转字典()):
            自身.活跃[运行.id]=会话

    def 完成(自身,运行号:str,停止原因:str):
        '写下运行结束并停止跟踪'
        会话=自身.活跃[运行号] if 运行号 in 自身.活跃 else None
        if 会话 is not None:
            记录=工具工作流运行结束数据(运行号,停止原因)
            自身._追加(会话,'tool-workflow/run-end',记录.转字典())
        自身.活跃.pop(运行号,None)

    def 放弃(自身,运行号:str):
        '丢掉跟踪，不再写结束'
        自身.活跃.pop(运行号,None)

def 呈现工作流调用(参数:dict)->dict:
    """进行中卡片：按工作流 meta 名标题的通用卡片。
    参数是 dict
    """
    return {
        'card':'generic',
        'title':'workflow: '+str(参数['meta']['name']),
        'rawInput':参数['script'],
    }

def 呈现工作流结果(参数:object,结果:object)->dict:
    '只返回通用卡片标记，标题与内容由客户端自取'
    return {'card':'generic'}

def 停止原因错误(结果:工作流结果)->工作流工具错误|None:
    '没有干净结束时，返回已经带上码的工具失败'
    if 结果.停止原因=='completed':
        return None
    if 结果.停止原因=='cancelled':
        尾巴='（'+结果.错误+'）' if 结果.错误 is not None else ''
        return 工作流工具错误('工作流运行已取消'+尾巴,'CANCELLED')
    if 结果.停止原因=='error':
        说明=结果.错误 if 结果.错误 is not None else '未知错误'
        return 工作流工具错误('工作流运行失败：'+说明,'RUN_FAILED')
    return 工作流工具错误('工作流运行异常结束（'+结果.停止原因+'）','RUN_FAILED')

def 渲染结果(名称值:str,已启动智能体数:int,返回值:object,最大字节:int)->str:
    """渲染运行结局文本：meta 名、智能体计数、以及（有上限的）JSON 值。
    上限按 UTF-8 字节
    """
    渲染文本=json.dumps(返回值,ensure_ascii=False,separators=(',',':'),allow_nan=False,indent=2)
    截断文本=截断utf8字节(渲染文本,最大字节)#切在字符边界
    丢掉=utf8字节数(渲染文本)-utf8字节数(截断文本)
    渲染文本=截断文本
    if 丢掉>0:
        渲染文本=渲染文本+'\n… [截断：另有 '+str(丢掉)+' 字节]'
    return '工作流 "'+名称值+'" 已完成（'+str(已启动智能体数)+' 个智能体）。\n返回值：\n'+渲染文本

def 任务结局于(结果:工作流结果,名称值:str,最大字节:int)->dict:
    '把已结算的后台运行映射成任务注册表要的结局'
    if 结果.停止原因=='completed':
        return {
            'status':'completed',
            'detail':str(结果.已启动智能体数)+' 个智能体',
            'result':渲染结果(名称值,结果.已启动智能体数,结果.结果值,最大字节),
        }
    if 结果.停止原因=='cancelled':
        return {'status':'killed'}
    if 结果.停止原因=='error':
        return {'status':'failed','detail':结果.错误 if 结果.错误 is not None else '未知错误'}
    return {'status':'failed','detail':'工作流运行异常结束（'+结果.停止原因+'）'}

def 启动后台运行(上下文:上下文,参数:dict,父智能体:object,写记录:bool,记录器:工作流记录器,镜像:工作流记录镜像,最大字节:int)->dict:
    '把一次运行登记为所属任务并立刻返回任务 id'
    任务服务:任务注册表|None=上下文.获取服务('jobs',False)
    if 任务服务 is None:
        raise 工作流工具错误(
            '后台任务不可用：请加载 @deepseek-ai/dsh-jobs 和 @deepseek-ai/dsh-tool-jobs',
            'TOOL_CONTEXT_UNAVAILABLE','ToolContextUnavailableError',
        )
    运行持有=None
    def 任务体(任务:object)->dict:
        '在任务启动器内拉起引擎运行'
        nonlocal 运行持有
        启动请求=工作流启动请求(参数['script'],参数['meta'],父智能体,参数['args'] if 'args' in 参数 else None)
        try:
            运行=上下文.workflowEngine.启动(启动请求)
        except 工作流错误 as 启动错误:
            收成工作流失败(启动错误)
        运行持有=运行
        镜像.开始(运行.id,任务)
        if 写记录:
            记录器.开始(父智能体.session,运行)
        class 结局任务:
            '给任务注册表 get 的结局包装'
            def get(自身,超时:object=None)->dict:
                '阻塞到任务结局。失败抛出'
                try:
                    结果=运行.取结果(超时)
                except BaseException as 等待错误:
                    if 写记录:
                        记录器.放弃(运行.id)
                    raise 等待错误
                try:#拆除失败只记日志
                    运行.销毁()
                except Exception as 销毁错误:
                    上下文.日志.警告('background workflow run '+str(运行.id)+' dispose failed: '+str(销毁错误))
                抛错=None
                try:
                    镜像.停止(运行.id)
                    if 写记录 and 结果 is not None:
                        记录器.完成(运行.id,结果.停止原因)
                except BaseException as 错误:
                    抛错=错误
                if 写记录:#无论成败都停止跟踪
                    记录器.放弃(运行.id)
                if 抛错 is not None:
                    raise 抛错
                if 结果 is None:
                    raise 工作流工具错误('工作流运行结束时没有结果','RUN_FAILED')
                return 任务结局于(结果,参数['meta']['name'],最大字节)

            def 等待(自身,超时:object=None)->dict:
                '阻塞到任务结局'
                return 自身.get(超时)#与 get 同一条路
        return {'done':结局任务()}
    编号=任务服务.启动({
        'kind':'workflow',
        'label':参数['meta']['name'],
        'owner':父智能体.id,
        'run':任务体,
    })
    return {'kind':'background','jobId':编号,'runId':运行持有.id}

class 工具_工作流插件:
    """登记面向模型的工作流工具与用法段落。
    配置值是 dict
    """
    依赖=['tools','workflowEngine','systemPrompt']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:工作流工具配置|dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        #先套配置，并写上只在用户点名时才用的用法段
        上下文=自身.上下文
        配置值=自身.配置值
        if not isinstance(配置值,工作流工具配置):
            配置值=工作流工具配置模式().校验数据(配置值)
        工具名=配置值.工具名
        最大字节=配置值.最大结果字节
        后台启用=配置值.允许后台
        记录器=工作流记录器(上下文)
        镜像=工作流记录镜像(上下文)
        上下文.systemPrompt.段落({
            'name':'tool:'+工具名,
            'order':上下文.systemPrompt.获取段落顺序('TOOL_WORKFLOW'),
            'text':'仅当用户明确要求工作流或大规模多智能体编排时，才使用 '+工具名+' 工具：你写一段 JavaScript 脚本（工具描述写明了确切格式），把工作扇出到许多子智能体，并带有阶段和结构化结果。一两处委派请优先用普通的 subagent 调用。',
        })

        def 渲染输出(参数:dict,结果值:dict)->list:
            '把结构化结果渲成文本块'
            if 结果值.get('kind')=='background':
                文本='工作流 "'+str(参数['meta']['name'])+'" 已作为任务 '+str(结果值['jobId'])+' 在后台启动。返回值随完成通知到达；用 job_output 查看，用 job_kill 停止。'
            else:
                文本=渲染结果(参数['meta']['name'],结果值['agentsStarted'],结果值['result'],最大字节)
            return [{'type':'text','text':文本}]

        def 执行(参数:dict,执行上下文:工具执行)->dict:
            '启动工作流运行，等到结束后返回。后台则立刻返回任务 id'
            #没有调用方不能记父；后台走任务，前台在这条线程上等
            if 执行上下文.智能体 is None:
                raise 工作流工具错误(
                    '工作流工具需要调用方智能体（exec.agent 为 undefined）',
                    'TOOL_CONTEXT_UNAVAILABLE','ToolContextUnavailableError',
                )
            父智能体=执行上下文.智能体
            写记录=执行上下文.父令牌 is None
            if 参数.get('run_in_background') is True:
                if not 后台启用:
                    raise 工作流工具错误('此工具已禁用 run_in_background','INVALID_ARGS','ToolArgsError')
                return 启动后台运行(上下文,参数,父智能体,写记录,记录器,镜像,最大字节)
            信号=None#执行对象不带信号
            参数值=参数['args'] if 'args' in 参数 and 参数['args'] is not None else None
            try:
                运行=上下文.workflowEngine.启动(工作流启动请求(参数['script'],参数['meta'],父智能体,参数值,None,None,信号))
            except 工作流错误 as 启动错误:
                收成工作流失败(启动错误)
            if 写记录:
                记录器.开始(父智能体.session,运行)
            结果值=None
            失败值=None
            #取结果、拆除、写记录。离开时一定丢掉跟踪
            try:
                结果值=运行.取结果()
                if 结果值 is None:
                    失败值=工作流工具错误('工作流运行结束时没有结果','RUN_FAILED')
                else:
                    失败值=停止原因错误(结果值)
                try:
                    运行.销毁()
                except BaseException as 错误:#拆除失败盖过先前结果
                    失败值=错误
                    raise 错误
                try:
                    if 写记录:#只有顶层运行记日志
                        if 结果值 is None and 失败值 is None:
                            失败值=工作流工具错误('工作流运行结束时没有结果','RUN_FAILED')
                        elif 结果值 is not None:
                            记录器.完成(运行.id,结果值.停止原因)
                except BaseException as 错误:
                    失败值=错误
                    raise 错误
                if 失败值 is not None:
                    raise 失败值
                return {'kind':'foreground','runId':运行.id,'agentsStarted':结果值.已启动智能体数,'result':结果值.结果值}
            finally:
                if 写记录:
                    记录器.放弃(运行.id)

        #按是否允许后台登记；后台字段只在开启时出现
        上下文.tools.登记(工具定义工具.定义工具({
            'name':工具名,
            'description':描述+(后台收尾 if 后台启用 else 前台收尾),
            'parameters':{
                'script':{
                    'type':'string',
                    'required':True,
                    'description':'纯 JavaScript 工作流脚本体（允许顶层 await；不要 `export const meta` 语句；以 `return <json-value>` 结束）。',
                },
                'meta':{
                    'type':'object',
                    'additionalProperties':True,
                    'required':True,
                    'description':'工作流身份块（纯 JSON，绝不是代码）。',
                    'properties':{
                        'name':{'type':'string','required':True,'description':'短 kebab-case 工作流名。'},
                        'description':{'type':'string','required':True,'description':'一行说明，写这个工作流做什么。'},
                        'whenToUse':{'type':'string','description':'可选，说明这个工作流何时适用。'},
                        'phases':{
                            'type':'array',
                            'description':'可选的阶段声明，由 phase() 调用按原文匹配。',
                            'items':{
                                'type':'object',
                                'additionalProperties':True,
                                'properties':{
                                    'title':{'type':'string','required':True,'description':'阶段标题，phase() 调用按这个字符串精确匹配。'},
                                    'detail':{'type':'string','description':'可选，一行阶段说明。'},
                                    'provider':{'type':'string','description':'可选，本阶段预期使用的 provider 覆盖。'},
                                    'model':{'type':'string','description':'可选，本阶段预期使用的 model 覆盖。'},
                                },
                            },
                        },
                    },
                },
                'args':{
                    'type':'object',
                    'additionalProperties':True,
                    'description':'可选的 JSON 输入，在脚本里作为全局 `args`（裸列表要包成字段，例如 {"files": [...]}）。',
                },
                **({'run_in_background':{
                    'type':'boolean',
                    'description':'作为后台任务运行：立刻返回任务 id，不再等待；返回值随完成通知到达。',
                }} if 后台启用 else {}),
            },
            'output':{
                'schema':{
                    'oneOf':[
                        {
                            'type':'object',
                            'additionalProperties':False,
                            'properties':{
                                'kind':{'type':'string','required':True,'const':'background'},
                                'jobId':{'type':'string','required':True},
                                'runId':{'type':'string','required':True},
                            },
                        },
                        {
                            'type':'object',
                            'additionalProperties':False,
                            'properties':{
                                'kind':{'type':'string','required':True,'const':'foreground'},
                                'runId':{'type':'string','required':True},
                                'agentsStarted':{'type':'integer','required':True},
                                'result':{'type':'json','required':True},
                            },
                        },
                    ],
                },
                'render':渲染输出,
            },
            'execute':执行,
            'presentCall':呈现工作流调用,
            'presentResult':呈现工作流结果,
        }))

default=工具_工作流插件
