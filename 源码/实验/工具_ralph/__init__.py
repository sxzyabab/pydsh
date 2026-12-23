'面向模型的前台 Ralph 循环，直接叠在子智能体缝上'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import json,uuid
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 紧凑json编码
from ...基础设施.通用工具 import utf8字节数,截断utf8字节
from ...依赖.schemastery import 字符串字段,整数字段
from ...内核.工具 import 工具定义工具,工具参数错误
from . import 异常
from ...子智能体.子智能体 import 子智能体启动请求,子智能体激活规格
from .异常 import (
    错误,拉尔夫类型非法,拉尔夫提供方缺失,拉尔夫提供方不支持,
    拉尔夫工作流失败,拉尔夫结果非法,拉尔夫轮次失败,拉尔夫需要智能体,包成工具失败,
)

__all__=[#Cordis 英文槽不入表
    '工具_ralph插件','配置',
]

配置={
    'subagentProvider':字符串字段(默认值='spawn'),
    'maxRounds':整数字段(默认值=256),
    'maxHandoffChars':整数字段(默认值=16_384),
    'maxResultChars':整数字段(默认值=16_384),
}
拉尔夫报告模式={
    'type':'object',
    'properties':{
        'status':{'type':'string','enum':['continue','complete','blocked']},
        'summary':{'type':'string'},
        'evidence':{'type':'array','items':{'type':'string'}},
        'nextSteps':{'type':'array','items':{'type':'string'}},
        'blocker':{'type':'string'},
    },
    'required':['status','summary','evidence','nextSteps','blocker'],
    'additionalProperties':False,
}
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

@数据类(frozen=True)
class 拉尔夫部署配置:
    '校验后的 Ralph 部署上限'
    提供方:str
    轮数上限:int
    交接上限:int
    结果上限:int

@数据类(frozen=True)
class 拉尔夫报告:
    '一轮子智能体交回的结构化交接'
    状态:str
    摘要:str
    证据:tuple
    下一步:tuple
    阻碍:str

    def 转字典(自身)->dict:
        '还原成工具输出用的驼峰字典'
        return {
            'status':自身.状态,
            'summary':自身.摘要,
            'evidence':list(自身.证据),
            'nextSteps':list(自身.下一步),
            'blocker':自身.阻碍,
        }

@数据类(frozen=True)
class 拉尔夫终态:
    '一次 Ralph 运行的终态'
    状态:str
    启动轮数:int
    报告:拉尔夫报告|None=None
    上一份:拉尔夫报告|None=None

    def 转字典(自身)->dict:
        '还原成工具输出用的驼峰字典'
        结果={'status':自身.状态,'roundsStarted':自身.启动轮数}
        if 自身.报告 is not None:
            结果['report']=自身.报告.转字典()
        if 自身.状态=='round-failed':
            结果['lastReport']=None if 自身.上一份 is None else 自身.上一份.转字典()
        return 结果

def 解析配置(配置值:dict)->拉尔夫部署配置:#不经 Loader 归一化也会走到这里，默认值仍要校验
    """解析并校验部署配置。
    配置值是 dict。
    外来配置在此校验正整数
    """
    提供方=配置值['subagentProvider'] if 'subagentProvider' in 配置值 else 'spawn'
    轮数上限=配置值['maxRounds'] if 'maxRounds' in 配置值 else 256
    交接上限=配置值['maxHandoffChars'] if 'maxHandoffChars' in 配置值 else 16384
    结果上限=配置值['maxResultChars'] if 'maxResultChars' in 配置值 else 16384
    if not isinstance(提供方,str) or len(提供方)==0 or 提供方!=提供方.strip():
        raise 拉尔夫类型非法('subagentProvider 必须是非空且已归一化的字符串')
    if isinstance(轮数上限,bool) or (not isinstance(轮数上限,int)) or 轮数上限<1:#布尔不算整数
        raise 拉尔夫类型非法('maxRounds 必须是正整数')
    if isinstance(交接上限,bool) or (not isinstance(交接上限,int)) or 交接上限<1:
        raise 拉尔夫类型非法('maxHandoffChars 必须是正整数')
    if isinstance(结果上限,bool) or (not isinstance(结果上限,int)) or 结果上限<1:
        raise 拉尔夫类型非法('maxResultChars 必须是正整数')
    return 拉尔夫部署配置(提供方,轮数上限,交接上限,结果上限)

def 解析轮数上限(请求值:object,天花板:int)->int:
    """解析本次轮数上限。
    工具参数是外来 JSON
    """
    轮数=天花板 if 请求值 is None else 请求值
    if isinstance(轮数,bool):
        raise 工具参数错误(['Ralph 的 maxRounds 必须是正整数'])
    if isinstance(轮数,float) and 轮数.is_integer():#JSON 数字会以整值浮点进来
        轮数=int(轮数)
    if (not isinstance(轮数,int)) or 轮数<1:
        raise 工具参数错误(['Ralph 的 maxRounds 必须是正整数'])
    if 轮数>天花板:
        raise 工具参数错误(['Ralph 的 maxRounds '+str(轮数)+' 超过了部署上限 '+str(天花板)])
    return 轮数

def 要求全新提供方(上下文:上下文,提供方名:str)->object:
    '校验全新结构化提供方'
    提供方=上下文.subagents.取提供方(提供方名)
    if 提供方 is None:
        raise 拉尔夫提供方缺失('Ralph 子智能体提供方 "'+提供方名+'" 未登记')
    能力=提供方.能力
    if 能力.输出模式 is not True:
        raise 拉尔夫提供方不支持('Ralph 子智能体提供方 "'+提供方名+'" 不支持结构化输出')
    if 提供方.继承父上下文 is True:
        raise 拉尔夫提供方不支持('Ralph 子智能体提供方 "'+提供方名+'" 会继承父上下文；Ralph 需要全新提供方')
    return 提供方

def 归一化文本(文本:object)->bool:
    '判断是否为非空且已 trim 的字符串'
    return isinstance(文本,str) and len(文本)>0 and 文本==文本.strip()

def 是否全为归一化文本(候选:object)->bool:
    '判断是否为归一化字符串数组'
    return isinstance(候选,list) and all(归一化文本(文本项) for 文本项 in 候选)

def 读取报告(报告值:object,最大字节:int)->拉尔夫报告:#跨提供方边界，子体交回的报告仍要整份校验
    """把子智能体交回的未知值校成单轮报告。
    值是 dict。
    上限按 UTF-8 字节
    """
    #非对象或字段集不对就拒绝
    if not isinstance(报告值,dict):
        raise 拉尔夫结果非法('Ralph 子智能体没有返回结构化的轮次报告')
    if ','.join(sorted(报告值.keys()))!='blocker,evidence,nextSteps,status,summary':
        raise 拉尔夫结果非法('Ralph 轮次报告必须恰好包含 status、summary、evidence、nextSteps、blocker 五个字段')
    #字符串字段必须是已归一化文本，数组只能装归一化文本
    if not 归一化文本(报告值['summary']):
        raise 拉尔夫结果非法('Ralph 轮次报告的 summary 必须是非空且已归一化的字符串')
    if not 是否全为归一化文本(报告值['evidence']) or not 是否全为归一化文本(报告值['nextSteps']):
        raise 拉尔夫结果非法('Ralph 轮次报告的 evidence 和 nextSteps 只能包含非空且已归一化的字符串')
    if not isinstance(报告值['blocker'],str) or 报告值['blocker']!=报告值['blocker'].strip():
        raise 拉尔夫结果非法('Ralph 轮次报告的 blocker 必须是已归一化的字符串')
    #continue、complete、blocked 各有固定组合
    状态=报告值['status']
    if 状态 not in ('continue','complete','blocked'):
        raise 拉尔夫结果非法('Ralph 轮次报告的 status 无效')
    报告=拉尔夫报告(
        状态,报告值['summary'],tuple(报告值['evidence']),
        tuple(报告值['nextSteps']),报告值['blocker'],
    )
    if 状态=='continue' and (len(报告.下一步)==0 or 报告.阻碍!=''):
        raise 拉尔夫结果非法('continue 状态的 Ralph 报告需要 nextSteps，且 blocker 为空')
    if 状态=='complete' and (len(报告.证据)==0 or len(报告.下一步)!=0 or 报告.阻碍!=''):
        raise 拉尔夫结果非法('complete 状态的 Ralph 报告需要 evidence、空的 nextSteps 和空的 blocker')
    if 状态=='blocked' and not 归一化文本(报告.阻碍):
        raise 拉尔夫结果非法('blocked 状态的 Ralph 报告需要具体的 blocker')
    字节数=utf8字节数(紧凑json编码(报告.转字典()))
    if 字节数>最大字节:
        raise 拉尔夫结果非法(f'Ralph 轮次报告超过 maxHandoffChars（{字节数} > {最大字节}）')
    return 报告

def 读取运行结果(终态值:object,轮数上限:int,交接上限:int)->拉尔夫终态:
    """把工具输出里的终态校回对象。
    值是 dict
    """
    #轮数不是 1 到上限之间的整数就拒绝
    if not isinstance(终态值,dict):
        raise 拉尔夫结果非法('Ralph 终态结果必须是对象')
    启动轮数=终态值['roundsStarted'] if 'roundsStarted' in 终态值 else None
    if isinstance(启动轮数,bool):
        raise 拉尔夫结果非法('Ralph 终态结果的 roundsStarted 必须是 1 到上限之间的整数')
    if isinstance(启动轮数,float) and 启动轮数.is_integer():#JSON 数字会以整值浮点进来
        启动轮数=int(启动轮数)
    if (not isinstance(启动轮数,int)) or 启动轮数<1 or 启动轮数>轮数上限:
        raise 拉尔夫结果非法('Ralph 终态结果的 roundsStarted 必须是 1 到上限之间的整数')
    状态=终态值['status'] if 'status' in 终态值 else None
    字段名串=','.join(sorted(终态值.keys()))
    #完成、阻塞、预算耗尽都带一份报告；轮次失败只在第一轮之后带上一份交接
    if 状态=='complete':
        if 字段名串!='report,roundsStarted,status':
            raise 拉尔夫结果非法('Ralph 终态结果的字段集不符合 complete')
        报告=读取报告(终态值['report'],交接上限)
        if 报告.状态!='complete':
            raise 拉尔夫结果非法('Ralph 终态结果里的报告状态不是 complete')
        return 拉尔夫终态('complete',启动轮数,报告)
    if 状态=='blocked':
        if 字段名串!='report,roundsStarted,status':
            raise 拉尔夫结果非法('Ralph 终态结果的字段集不符合 blocked')
        报告=读取报告(终态值['report'],交接上限)
        if 报告.状态!='blocked':
            raise 拉尔夫结果非法('Ralph 终态结果里的报告状态不是 blocked')
        return 拉尔夫终态('blocked',启动轮数,报告)
    if 状态=='budget-limited':
        if 字段名串!='report,roundsStarted,status':
            raise 拉尔夫结果非法('Ralph 终态结果的字段集不符合 budget-limited')
        if 启动轮数!=轮数上限:
            raise 拉尔夫结果非法('Ralph 终态结果在达到轮数上限之前返回了 budget-limited')
        报告=读取报告(终态值['report'],交接上限)
        if 报告.状态!='continue':
            raise 拉尔夫结果非法('Ralph 终态结果里的报告状态不是 continue')
        return 拉尔夫终态('budget-limited',启动轮数,报告)
    if 状态=='round-failed':
        if 字段名串!='lastReport,roundsStarted,status':
            raise 拉尔夫结果非法('Ralph 终态结果的字段集不符合 round-failed')
        上一份=终态值['lastReport'] if 'lastReport' in 终态值 else None
        if 启动轮数==1:
            if 上一份 is not None:
                raise 拉尔夫结果非法('Ralph 终态结果的第一轮失败不能带上一份交接')
            return 拉尔夫终态('round-failed',启动轮数)
        if 上一份 is None:
            raise 拉尔夫结果非法('Ralph 终态结果的轮次失败缺少上一份交接')
        报告=读取报告(上一份,交接上限)
        if 报告.状态!='continue':
            raise 拉尔夫结果非法('Ralph 终态结果里的上一份报告状态不是 continue')
        return 拉尔夫终态('round-failed',启动轮数,None,报告)
    raise 拉尔夫结果非法('Ralph 终态结果的 status 无效')

def 约束结果(文本:str,最大字节:int)->str:#上限含信封和截断标记
    '按 UTF-8 字节上限截断结果文本'
    标记字节数=utf8字节数(截断标记)
    if utf8字节数(文本)<=最大字节:
        return 文本
    if 最大字节<=标记字节数:
        return 截断utf8字节(截断标记,最大字节)
    正文=截断utf8字节(文本,最大字节-标记字节数)
    return 正文+截断标记

def 渲染结果(结果:拉尔夫终态,最大字节:int)->str:#自我报告不是独立认证
    """把干净终态渲成模型可见文本。
    上限按 UTF-8 字节
    """
    启动轮数=结果.启动轮数
    轮数=str(启动轮数)+(' round' if 启动轮数==1 else ' rounds')#客户端用 rounds? 切开这段英文
    状态=结果.状态
    报告文本=json.dumps(结果.报告.转字典(),ensure_ascii=False,separators=(',',':'),allow_nan=False,indent=2)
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

def 渲染轮次失败(结果:拉尔夫终态,最大字节:int)->str:
    '把轮次失败渲成错误文本'
    头='Ralph 第 '+str(结果.启动轮数)+' 轮的子智能体在产出结构化报告之前失败。'
    if 结果.上一份 is None:
        文本=头+'\n没有可用的上一份交接。'
    else:
        文本=头+'\n上一份成功交接：\n'+json.dumps(结果.上一份.转字典(),ensure_ascii=False,separators=(',',':'),allow_nan=False,indent=2)
    return 约束结果(文本,最大字节)

def 呈现调用(参数:dict)->dict:
    """渲染调用中卡片。
    参数是 dict
    """
    return {'card':'generic','title':'ralph','rawInput':参数['objective']}

def 呈现结果(参数:object,结果:object)->dict:
    '渲染完成后卡片'
    _=参数#呈现不读参数
    _=结果#呈现不读结果
    return {'card':'generic'}

class 工具_ralph插件:
    """登记 Ralph 工具与用法段落。
    配置值是 dict
    """
    依赖=['tools','subagents','systemPrompt']
    Config=配置#Cordis 配置槽

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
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

        def 渲染输出(参数:object,结果值:dict)->list:
            """把结构化结果渲成文本块。
            值是 dict
            """
            _=参数#渲染不读参数
            终态=读取运行结果(结果值['result'],部署配置.轮数上限,部署配置.交接上限)
            return [{'type':'text','text':渲染结果(终态,部署配置.结果上限)}]

        def 执行(参数:dict,执行上下文:工具执行)->dict:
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
            轮数上限=解析轮数上限(参数['maxRounds'] if 'maxRounds' in 参数 else None,部署配置.轮数上限)
            要求全新提供方(上下文,部署配置.提供方)

            #每轮起一个全新子智能体，跨轮只传结构化交接
            上一份=None
            终态=None
            轮次=1
            while 轮次<=轮数上限:
                交接='（无——这是第一轮）' if 上一份 is None else 紧凑json编码(上一份.转字典())
                提示='\n\n'.join((
                    '你是前台 Ralph 循环里的一名全新工作线程。你收不到父对话，也没有先前的子会话。不要调用 ralph 工具：这一轮已经是它的工作线程。',
                    f'不可更改的目标：\n{目标}',
                    f'Ralph 轮次：第 {轮次} 轮，共 {轮数上限} 轮。',
                    '共享工作区及其当前工作树是长期记忆和事实来源。行动前先查看它们，保留已有工作，做范围内的具体工作，并核实你改过的内容。上一份报告只当作有界交接；对照工作区确认它。',
                    f'上一份结构化交接：\n{交接}',
                    '返回一份报告，字符串必须精确且已归一化。仍有有用工作时使用 status continue，且 nextSteps 至少一项；只有有具体 evidence 且没有 nextSteps 时才 complete；只有没有人类输入或外部状态变化就无法取得有意义进展时才 blocked。除非 blocked，blocker 必须为空。',
                ))
                try:
                    激活=上下文.subagents.启动激活(子智能体激活规格(
                        部署配置.提供方,
                        f'ralph-loop child {轮次}',
                        子智能体启动请求(
                            ({'type':'text','text':提示},),父方,
                            输出模式=拉尔夫报告模式,
                        ),
                        'caller',
                    ))
                except Exception as 启动错误:
                    raise 拉尔夫工作流失败(f'Ralph 工作流失败：{启动错误}') from 启动错误
                门闩=激活.结果
                try:
                    try:
                        结果=门闩.result()
                    except BaseException as 子错误:
                        raise 拉尔夫工作流失败(f'Ralph 工作流失败：{子错误}') from 子错误
                finally:
                    #拆除失败只记日志，不盖过已有结果
                    try:
                        激活.拆除()
                    except Exception as 拆除错误:
                        上下文.日志.警告(f'tool-ralph：子智能体拆除失败：{拆除错误}')
                #子体没完成或没交结构化输出时按轮次失败收尾，保留已成功交接
                if 结果.停止原因!='completed' or 结果.结构化 is None:
                    终态=拉尔夫终态('round-failed',轮次,None,上一份)
                    break
                报告=读取报告(结果.结构化,部署配置.交接上限)
                if 报告.状态=='complete' or 报告.状态=='blocked':
                    终态=拉尔夫终态(报告.状态,轮次,报告)
                    break
                上一份=报告
                轮次+=1
            if 终态 is None:
                终态=拉尔夫终态('budget-limited',轮数上限,上一份)
            if 终态.状态=='round-failed':
                raise 拉尔夫轮次失败(渲染轮次失败(终态,部署配置.结果上限))
            return {'runId':str(uuid.uuid4()),'agentsStarted':终态.启动轮数,'result':终态.转字典()}

        #登记 ralph 的参数、输出和呈现
        上下文.tools.register(工具定义工具.定义工具({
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
                    'description':'可选的正整数轮数上限，受部署上限约束。',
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
