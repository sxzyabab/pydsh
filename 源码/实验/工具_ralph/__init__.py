'面向模型的前台 Ralph 循环，叠在工作流与子智能体缝上'
import json
from ...基础设施.通用工具 import 紧凑json编码
from ...基础设施.通用工具 import utf8字节数,截断utf8字节
from ...依赖.schemastery import 字符串字段,整数字段
from ...内核.工具 import 定义工具,工具参数错误
__all__=[#Cordis 英文槽不入表
    '工具_ralph插件','配置','拉尔夫元数据','拉尔夫脚本',
    '解析配置','解析轮数上限','要求全新提供方','是否记录','归一化文本','是否全为归一化文本',
    '读取报告','读取运行结果','停止原因错误','约束结果','渲染结果','渲染轮次失败',
    '呈现调用','呈现结果','错误','工具_ralph插件',
]

配置={
    'subagentProvider':字符串字段(默认值='spawn'),
    'maxRounds':整数字段(默认值=256),
    'maxHandoffChars':整数字段(默认值=16_384),
    'maxResultChars':整数字段(默认值=16_384),
}

拉尔夫元数据={
    'name':'ralph-loop',
    'description':'用每轮一个全新子智能体和有界的结构化交接，朝一个目标迭代。',
    'phases':[{'title':'全新智能体轮次','detail':'每一轮 Ralph 使用一份干净的子上下文。'}],
}
# 固定的、部署所有的编排。模型只提供数据；它改不了循环、提供方路由、模式或交接校验。字面量保持原文。
拉尔夫脚本=r'''
const reportSchema = {
  type: 'object',
  properties: {
    status: { type: 'string', enum: ['continue', 'complete', 'blocked'] },
    summary: { type: 'string' },
    evidence: { type: 'array', items: { type: 'string' } },
    nextSteps: { type: 'array', items: { type: 'string' } },
    blocker: { type: 'string' },
  },
  required: ['status', 'summary', 'evidence', 'nextSteps', 'blocker'],
  additionalProperties: false,
}

function normalizedText(value) {
  return typeof value === 'string' && value.length > 0 && value === value.trim()
}

function normalizedList(value) {
  return Array.isArray(value) && value.every(normalizedText)
}

function validateReport(report) {
  if (report === null || typeof report !== 'object' || Array.isArray(report)) {
    throw new Error('Ralph 子智能体没有返回结构化的轮次报告')
  }
  if (!normalizedText(report.summary)) {
    throw new Error('Ralph 轮次报告的 summary 必须是非空且已归一化的字符串')
  }
  if (!normalizedList(report.evidence) || !normalizedList(report.nextSteps)) {
    throw new Error('Ralph 轮次报告的 evidence 和 nextSteps 只能包含非空且已归一化的字符串')
  }
  if (typeof report.blocker !== 'string' || report.blocker !== report.blocker.trim()) {
    throw new Error('Ralph 轮次报告的 blocker 必须是已归一化的字符串')
  }
  switch (report.status) {
    case 'continue':
      if (report.nextSteps.length === 0 || report.blocker !== '') {
        throw new Error('continue 状态的 Ralph 报告需要 nextSteps，且 blocker 为空')
      }
      break
    case 'complete':
      if (report.evidence.length === 0 || report.nextSteps.length !== 0 || report.blocker !== '') {
        throw new Error('complete 状态的 Ralph 报告需要 evidence、空的 nextSteps 和空的 blocker')
      }
      break
    case 'blocked':
      if (!normalizedText(report.blocker)) {
        throw new Error('blocked 状态的 Ralph 报告需要具体的 blocker')
      }
      break
    default:
      throw new Error('Ralph 轮次报告的 status 无效')
  }
  const serialized = JSON.stringify(report)
  if (serialized.length > args.maxHandoffChars) {
    throw new Error('Ralph 轮次报告超过 maxHandoffChars（' + serialized.length + ' > ' + args.maxHandoffChars + '）')
  }
  return report
}

let previous
phase('全新智能体轮次')
for (let round = 1; round <= args.maxRounds; round += 1) {
  const prior = previous === undefined ? '（无——这是第一轮）' : JSON.stringify(previous)
  const prompt = [
    '你是前台 Ralph 循环里的一名全新工作线程。你收不到父对话，也没有先前的子会话。不要调用 ralph 工具：这一轮已经是它的工作线程。',
    '不可更改的目标：\n' + args.objective,
    'Ralph 轮次：第 ' + round + ' 轮，共 ' + args.maxRounds + ' 轮。',
    '共享工作区及其当前工作树是长期记忆和事实来源。行动前先查看它们，保留已有工作，做范围内的具体工作，并核实你改过的内容。上一份报告只当作有界交接；对照工作区确认它。',
    '上一份结构化交接：\n' + prior,
    '返回一份报告，字符串必须精确且已归一化。仍有有用工作时使用 status continue，且 nextSteps 至少一项；只有有具体 evidence 且没有 nextSteps 时才 complete；只有没有人类输入或外部状态变化就无法取得有意义进展时才 blocked。除非 blocked，blocker 必须为空。',
  ].join('\n\n')
  const rawReport = await agent(prompt, {
    label: 'Ralph 第 ' + round + ' 轮',
    phase: '全新智能体轮次',
    schema: reportSchema,
  })
  if (rawReport === null) {
    return { status: 'round-failed', roundsStarted: round, lastReport: previous ?? null }
  }
  const report = validateReport(rawReport)
  if (report.status === 'complete') return { status: 'complete', roundsStarted: round, report }
  if (report.status === 'blocked') return { status: 'blocked', roundsStarted: round, report }
  previous = report
}
return { status: 'budget-limited', roundsStarted: args.maxRounds, report: previous }
'''
描述=(
    '以前台的全新智能体 Ralph 循环朝一个不可更改的目标推进。'
    +'仅当直接对话的人明确要求 Ralph 或全新智能体迭代时使用。每一轮'
    +'新开一个子智能体，没有父对话，也没有先前的子会话；共享工作区是'
    +'长期记忆，轮次之间只传递有界的结构化报告。当工作线程报告完成或具体阻碍，或达到轮数上限时，这次调用返回。同一会话里的普通长期工作'
    +'属于 goal 工具。'
)
截断标记='\n… [已截断]'
拉尔夫输出属性={
    'runId':{'type':'string','required':True},
    'agentsStarted':{'type':'integer','required':True},
    'result':{'type':'json','required':True},
}#框架把这份字段表推断成只读输出
def 解析配置(配置值):#不经 Loader 归一化也会走到这里，默认值仍要校验
    """解析并校验部署配置。
    配置值是 dict。
    外来 JSON 在此校验安全整数
    """
    提供方=配置值['subagentProvider'] if 'subagentProvider' in 配置值 else 'spawn'
    轮数上限=配置值['maxRounds'] if 'maxRounds' in 配置值 else 256
    交接上限=配置值['maxHandoffChars'] if 'maxHandoffChars' in 配置值 else 16384
    结果上限=配置值['maxResultChars'] if 'maxResultChars' in 配置值 else 16384
    if not isinstance(提供方,str) or len(提供方)==0 or 提供方!=提供方.strip():
        raise 拉尔夫类型非法('subagentProvider 必须是非空且已归一化的字符串')
    if isinstance(轮数上限,bool) or (not isinstance(轮数上限,int)) or 轮数上限<1 or abs(轮数上限)>9007199254740991:#布尔不算整数；上界是 JS 安全整数
        raise 拉尔夫类型非法('maxRounds 必须是正的安全整数')
    if isinstance(交接上限,bool) or (not isinstance(交接上限,int)) or 交接上限<1 or abs(交接上限)>9007199254740991:
        raise 拉尔夫类型非法('maxHandoffChars 必须是正的安全整数')
    if isinstance(结果上限,bool) or (not isinstance(结果上限,int)) or 结果上限<1 or abs(结果上限)>9007199254740991:
        raise 拉尔夫类型非法('maxResultChars 必须是正的安全整数')
    return {
        'subagentProvider':提供方,
        'maxRounds':轮数上限,
        'maxHandoffChars':交接上限,
        'maxResultChars':结果上限,
    }

def 解析轮数上限(请求值,天花板):
    """解析本次轮数上限。
    工具参数是外来 JSON
    """
    轮数=天花板 if 请求值 is None else 请求值
    if isinstance(轮数,bool):
        raise 工具参数错误(['Ralph 的 maxRounds 必须是正的安全整数'])
    if isinstance(轮数,float) and 轮数.is_integer():#JSON 数字会以整值浮点进来
        轮数=int(轮数)
    if (not isinstance(轮数,int)) or 轮数<1 or abs(轮数)>9007199254740991:
        raise 工具参数错误(['Ralph 的 maxRounds 必须是正的安全整数'])
    if 轮数>天花板:
        raise 工具参数错误(['Ralph 的 maxRounds '+str(轮数)+' 超过了部署上限 '+str(天花板)])
    return 轮数

def 要求全新提供方(上下文,提供方名):
    '校验全新结构化提供方'
    提供方=上下文.subagents.取提供方(提供方名)
    if 提供方 is None:
        raise 拉尔夫提供方缺失('Ralph 子智能体提供方 "'+提供方名+'" 未登记')
    能力=提供方.能力
    if 'outputSchema' not in 能力 or 能力['outputSchema'] is False:
        raise 拉尔夫提供方不支持('Ralph 子智能体提供方 "'+提供方名+'" 不支持结构化输出')
    if 提供方.继承父上下文 is True:
        raise 拉尔夫提供方不支持('Ralph 子智能体提供方 "'+提供方名+'" 会继承父上下文；Ralph 需要全新提供方')
    return 提供方

def 是否记录(候选):
    '判断是否为非 null 非数组的映射'
    return isinstance(候选,dict)#跨边界的普通对象在这里是 dict

def 归一化文本(文本):
    '判断是否为非空且已 trim 的字符串'
    return isinstance(文本,str) and len(文本)>0 and 文本==文本.strip()

def 是否全为归一化文本(候选):
    '判断是否为归一化字符串数组'
    return isinstance(候选,list) and all(归一化文本(文本项) for 文本项 in 候选)

def 读取报告(报告值,期望状态,最大字节):#跨提供方边界，固定脚本的报告仍要再校一遍
    """把未知值校成单轮报告。
    值是 dict。
    上限按 UTF-8 字节
    """
    #字段集或文本形态不对就拒绝
    字段名串=','.join(sorted(报告值.keys())) if isinstance(报告值,dict) else ''
    if (not isinstance(报告值,dict)
        or 字段名串!='blocker,evidence,nextSteps,status,summary'
        or 报告值['status']!=期望状态
        or not 归一化文本(报告值['summary'])
        or not 是否全为归一化文本(报告值['evidence'])
        or not 是否全为归一化文本(报告值['nextSteps'])
        or not isinstance(报告值['blocker'],str)
        or 报告值['blocker']!=报告值['blocker'].strip()):
        raise 拉尔夫结果非法('Ralph 工作流返回了形态错误的轮次报告')
    报告={
        'status':期望状态,
        'summary':报告值['summary'],
        'evidence':报告值['evidence'],
        'nextSteps':报告值['nextSteps'],
        'blocker':报告值['blocker'],
    }
    #continue、complete、blocked 各有固定组合
    if 期望状态=='continue' and (len(报告['nextSteps'])==0 or 报告['blocker']!=''):
        raise 拉尔夫结果非法('Ralph 工作流返回了无效的 continue 报告')
    if 期望状态=='complete' and (len(报告['evidence'])==0 or len(报告['nextSteps'])!=0 or 报告['blocker']!=''):
        raise 拉尔夫结果非法('Ralph 工作流返回了无效的 complete 报告')
    if 期望状态=='blocked' and not 归一化文本(报告['blocker']):
        raise 拉尔夫结果非法('Ralph 工作流返回了无效的 blocked 报告')
    字节数=utf8字节数(紧凑json编码(报告))
    if 字节数>最大字节:
        raise 拉尔夫结果非法('Ralph 工作流返回的交接过大（'+str(字节数)+' > '+str(最大字节)+'）')
    return 报告

def 读取运行结果(终态值,轮数上限,交接上限):
    """把未知值校成终态结果。
    值是 dict
    """
    #轮数不是 1 到上限之间的安全整数就拒绝
    if not isinstance(终态值,dict):
        raise 拉尔夫结果非法('Ralph 工作流返回了形态错误的终态结果')
    启动轮数=终态值['roundsStarted'] if 'roundsStarted' in 终态值 else None
    if isinstance(启动轮数,bool):
        raise 拉尔夫结果非法('Ralph 工作流返回了形态错误的终态结果')
    if isinstance(启动轮数,float) and 启动轮数.is_integer():
        启动轮数=int(启动轮数)
    if (not isinstance(启动轮数,int)) or 启动轮数<1 or 启动轮数>轮数上限 or abs(启动轮数)>9007199254740991:
        raise 拉尔夫结果非法('Ralph 工作流返回了形态错误的终态结果')
    状态=终态值['status'] if 'status' in 终态值 else None
    字段名串=','.join(sorted(终态值.keys()))
    #完成、阻塞、预算耗尽都带一份报告；轮次失败只在第一轮之后带上一份交接
    if 状态=='complete':
        if 字段名串!='report,roundsStarted,status':
            raise 拉尔夫结果非法('Ralph 工作流返回了形态错误的终态结果')
        return {'status':'complete','roundsStarted':启动轮数,'report':读取报告(终态值['report'],'complete',交接上限)}
    if 状态=='blocked':
        if 字段名串!='report,roundsStarted,status':
            raise 拉尔夫结果非法('Ralph 工作流返回了形态错误的终态结果')
        return {'status':'blocked','roundsStarted':启动轮数,'report':读取报告(终态值['report'],'blocked',交接上限)}
    if 状态=='budget-limited':
        if 字段名串!='report,roundsStarted,status':
            raise 拉尔夫结果非法('Ralph 工作流返回了形态错误的终态结果')
        if 启动轮数!=轮数上限:
            raise 拉尔夫结果非法('Ralph 工作流在达到轮数上限之前返回了 budget-limited')
        return {'status':'budget-limited','roundsStarted':启动轮数,'report':读取报告(终态值['report'],'continue',交接上限)}
    if 状态=='round-failed':
        if 字段名串!='lastReport,roundsStarted,status':
            raise 拉尔夫结果非法('Ralph 工作流返回了形态错误的终态结果')
        上一份=终态值['lastReport'] if 'lastReport' in 终态值 else None
        if 启动轮数==1:
            if 上一份 is not None:
                raise 拉尔夫结果非法('Ralph 工作流返回了无效的第一轮失败')
            return {'status':'round-failed','roundsStarted':启动轮数}
        if 上一份 is None:
            raise 拉尔夫结果非法('Ralph 工作流返回了轮次失败，但没有上一份交接')
        return {
            'status':'round-failed',
            'roundsStarted':启动轮数,
            'lastReport':读取报告(上一份,'continue',交接上限),
        }
    raise 拉尔夫结果非法('Ralph 工作流返回了未知的终态')

def 停止原因错误(结果):#非干净结束是工具错误，不是部分成功
    """把停止原因映射为工具错误文案。
    结果是 dict
    """
    原因=结果['stopReason']
    if 原因=='completed':
        return None
    if 原因=='cancelled':
        错误值=结果['error'] if 'error' in 结果 else None
        return 'Ralph 工作流已取消' if 错误值 is None else 'Ralph 工作流已取消（'+str(错误值)+'）'
    if 原因=='error':
        错误值=结果['error'] if 'error' in 结果 else None
        return 'Ralph 工作流失败：'+(str(错误值) if 错误值 is not None else '未知错误')
    return 'Ralph 工作流异常结束（'+str(原因)+'）'

def 约束结果(文本,最大字节):#上限含信封和截断标记
    '按 UTF-8 字节上限截断结果文本'
    标记字节数=utf8字节数(截断标记)
    if utf8字节数(文本)<=最大字节:
        return 文本
    if 最大字节<=标记字节数:
        return 截断utf8字节(截断标记,最大字节)
    正文=截断utf8字节(文本,最大字节-标记字节数)
    return 正文+截断标记

def 渲染结果(结果,最大字节):#自我报告不是独立认证
    """把干净终态渲成模型可见文本。
    结果是 dict。
    上限按 UTF-8 字节
    """
    启动轮数=结果['roundsStarted']
    轮数=str(启动轮数)+(' round' if 启动轮数==1 else ' rounds')#客户端用 rounds? 切开这段英文
    状态=结果['status']
    报告文本=json.dumps(结果['report'],ensure_ascii=False,separators=(',',':'),allow_nan=False,indent=2)
    #英文前缀和 Final report 分隔符供客户端解析；认不出前缀时不画徽章
    if 状态=='complete':
        文本='Ralph worker reported completion after '+轮数+'.\nFinal report:\n'+报告文本
    elif 状态=='blocked':
        文本='Ralph worker reported a blocker after '+轮数+'.\nFinal report:\n'+报告文本
    elif 状态=='budget-limited':
        文本='Ralph reached its '+轮数+' limit; the worker reported work remaining.\nFinal report:\n'+报告文本
    else:
        文本='Ralph worker finished after '+轮数+'.\nFinal report:\n'+报告文本
    return 约束结果(文本,最大字节)

def 渲染轮次失败(结果,最大字节):
    """把轮次失败渲成错误文本。
    结果是 dict
    """
    头='Ralph 第 '+str(结果['roundsStarted'])+' 轮的子智能体在产出结构化报告之前失败。'
    上一份=结果['lastReport'] if 'lastReport' in 结果 else None
    if 上一份 is None:
        文本=头+'\n没有可用的上一份交接。'
    else:
        文本=头+'\n上一份成功交接：\n'+json.dumps(上一份,ensure_ascii=False,separators=(',',':'),allow_nan=False,indent=2)
    return 约束结果(文本,最大字节)

def 呈现调用(参数):
    """渲染调用中卡片。
    参数是 dict
    """
    return {'card':'generic','title':'ralph','rawInput':参数['objective']}

def 呈现结果(参数,结果):
    '渲染完成后卡片'
    _=参数#呈现不读参数
    _=结果#呈现不读结果
    return {'card':'generic'}

from .异常 import (
    错误,拉尔夫类型非法,拉尔夫提供方缺失,拉尔夫提供方不支持,
    拉尔夫工作流失败,拉尔夫结果非法,拉尔夫轮次失败,拉尔夫需要智能体,包成工具失败,
)

class 工具_ralph插件:
    """登记 Ralph 工具与用法段落。
    配置值是 dict
    """
    依赖=['tools','workflowEngine','subagents','systemPrompt']
    Config=配置#Cordis 配置槽

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '启动时登记 ralph 的用法段和工具'
        上下文=自身.上下文
        配置值=自身.配置值
        if 配置值 is None:
            配置值={}
        部署配置=解析配置(配置值)
        上下文.systemPrompt.段落({
            'name':'tool:ralph',
            'order':116,#紧挨工作流工具用法段
            'text':'仅当直接对话的人明确要求 Ralph 循环或全新智能体的迭代执行时，才使用 ralph 工具。每一轮 Ralph 都启动一个没有对话种子的全新子智能体，并把共享工作区当作耐久记忆。完成和阻碍是工作线程的报告，不是独立评估。普通的长期目标使用同一会话的 goal 工具；有界的委派和扇出使用普通子智能体或工作流。',
        })

        def 渲染输出(参数,结果值):
            """把结构化结果渲成文本块。
            值是 dict
            """
            _=参数#渲染不读参数
            return [{'type':'text','text':渲染结果(结果值['result'],部署配置['maxResultChars'])}]

        def 执行(参数,执行上下文):
            """执行一次 Ralph 工具调用。
            参数与执行上下文都是 dict
            """
            #没有调用方或目标为空时失败，并先确认提供方是全新的
            if 执行上下文.智能体 is None:
                raise 拉尔夫需要智能体('Ralph 工具需要调用方智能体（exec.agent 为 undefined）')
            父方=执行上下文.智能体
            目标=参数['objective'].strip() if 'objective' in 参数 and isinstance(参数['objective'],str) else ''
            if len(目标)==0:
                raise 工具参数错误(['Ralph 的 objective 必须是非空字符串'])
            轮数上限=解析轮数上限(参数['maxRounds'] if 'maxRounds' in 参数 else None,部署配置['maxRounds'])
            要求全新提供方(上下文,部署配置['subagentProvider'])

            #子智能体上限等于这一轮的轮数
            运行=上下文.workflowEngine.启动({
                'script':拉尔夫脚本,
                'meta':拉尔夫元数据,
                'args':{'objective':目标,'maxRounds':轮数上限,'maxHandoffChars':部署配置['maxHandoffChars']},
                'subagentProvider':部署配置['subagentProvider'],
                'maxTotalAgents':轮数上限,
                'parent':父方,
            })
            盒={'值':None,'错误':None}
            def 接上销毁():
                '拆除。销毁自己会等到落定'
                try:
                    运行.销毁()
                except BaseException as 错误:#拆除失败盖过先前结果
                    盒['错误']=错误
                    盒['值']=None

            #取结果会阻塞到脚本落定；轮次失败报成工具错误。成败之后都先拆除
            try:
                运行结算=运行.取结果()
                结果字典={'stopReason':运行结算.停止原因,'agentsStarted':运行结算.已启动智能体数,'value':运行结算.值}
                if 运行结算.错误 is not None:
                    结果字典['error']=运行结算.错误
                错误文案=停止原因错误(结果字典)
                if 错误文案 is not None:
                    raise 拉尔夫工作流失败(错误文案)
                终态=读取运行结果(运行结算.值,轮数上限,部署配置['maxHandoffChars'])
                if 终态['status']=='round-failed':
                    raise 拉尔夫轮次失败(渲染轮次失败(终态,部署配置['maxResultChars']))
                盒['值']={'runId':运行.id,'agentsStarted':运行结算.已启动智能体数,'result':终态}
            except BaseException as 抛错:
                盒['错误']=抛错
            接上销毁()
            if 盒['错误'] is not None:
                错误=盒['错误']
                if isinstance(错误,BaseException):
                    raise 错误
                raise RuntimeError(str(错误))
            return 盒['值']

        #登记 ralph 的参数、输出和呈现
        上下文.tools.register(定义工具({
            'name':'ralph',
            'description':描述,
            'parameters':{
                'objective':{
                    'type':'string',
                    'required':True,
                    'description':'每一轮全新 Ralph 都使用的、不可更改的完成目标。',
                },
                'maxRounds':{
                    'type':'number',
                    'description':'可选的正安全整数轮数上限，受部署上限约束。',
                },
            },
            'output':{
                'schema':{
                    'type':'object',
                    'additionalProperties':False,
                    'properties':拉尔夫输出属性,
                },
                'render':渲染输出,
            },
            'execute':包成工具失败(执行),
            'presentCall':呈现调用,
            'presentResult':呈现结果,
        }))

default=工具_ralph插件

