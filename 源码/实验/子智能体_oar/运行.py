'一次性 OAR 执行、根答复选择，以及本运行拥有的会话释放'
from __future__ import annotations
from collections.abc import Callable as 可调用
import threading,uuid
from concurrent.futures import Future as 未来
from ...内核.会话 import 会话标识
from ...子智能体.子智能体 import 工作目录工具,跑结果工具
from ...基础设施.通用工具 import 当前毫秒
from .环境 import 环境覆盖

线程=threading.Thread

__all__=['运行规格','文本任务','启动运行']

失败建议=frozendict({
    'installation':'重试前请先安装并认证所选运行时。',
    'startup':'请检查运行时的安装、认证和启动设置。',
    'turn':'重试前请检查所选运行时及其账号。',
    'abort':'运行时没有接受中断；已请求拆除会话。',
    'dispose':'运行时可能仍在活动；开始另一个任务前请先检查它。',
})

def 要求默认运行时(标识:object)->object:
    '从 OAR 默认注册表取出运行时。中文树没有 @botiverse/oar'
    raise ModuleNotFoundError('@botiverse/oar')

def 等待回合结束(会话:object,序号:object,输入标识:object)->object:
    '等到这次输入对应的回合结束。实现在 @botiverse/oar/observe'
    raise ModuleNotFoundError('@botiverse/oar/observe')

class 运行失败(Exception):
    '带阶段和类别的 OAR 失败。消息会进入父侧诊断，保持英文'
    def __init__(自身,阶段:str,类别:str,原因:object=None):
        '拼出阶段、类别和建议'
        super().__init__('OAR 子智能体失败（阶段：'+阶段+'；类别：'+类别+'）。'+失败建议[阶段])
        自身.阶段=阶段
        自身.类别=类别
        自身.name='OarFailure'
        if 原因 is not None:
            自身.cause=原因
            自身.__cause__=原因

class 运行规格:
    '一个提供方实例拥有的已解析部署设置和运行时'
    def __init__(自身,运行时:object,环境:dict,启动参数:tuple,模型:str|None=None,力度:str|None=None,超时毫秒:int|None=None,出错:可调用|None=None):
        '记下运行时、显式环境和可选时限'
        自身.运行时=运行时
        自身.模型=模型
        自身.力度=力度
        自身.环境=环境
        自身.启动参数=启动参数
        自身.超时毫秒=超时毫秒
        自身.出错=出错

def 文本任务(提示:object)->str:
    '打开原生会话前校验这一次文本任务。按原顺序拼接，不插入分隔'
    if len(提示)==0:
        raise ValueError('subagent-oar：一次性任务只能包含文本块')
    文本=[]
    for 内容块 in 提示:
        if 内容块['type']!='text':
            raise ValueError('subagent-oar：一次性任务只能包含文本块')
        文本.append(内容块['text'])
    if all(len(文本项.strip())==0 for 文本项 in 文本):
        raise ValueError('subagent-oar：一次性任务不能为空')
    return ''.join(文本)

def 报告失败(规格:运行规格,错误:object):
    '诊断观察者不能替换运行结果'
    try:
        if 规格.出错 is not None:
            规格.出错(错误,'error')
    except Exception:
        return

def 释放会话(会话:object,规格:运行规格)->object:
    '释放失败改写成 dispose 阶段的运行失败'
    try:
        return 会话.dispose()
    except Exception as 错误:
        失败对象=运行失败('dispose','unknown',错误)
        报告失败(规格,失败对象)
        raise 失败对象

def 完成回合(结局:object,输出:list)->dict:
    '把 OAR 回合结局收成子智能体结果'
    种类=结局['kind'] if isinstance(结局,dict) else 结局.kind
    if 种类=='completed':
        return {'output':输出,'stopReason':'completed'}
    if 种类=='aborted':
        return {'output':输出,'stopReason':'aborted'}
    if 种类=='failed':
        失败类=结局['failure'] if isinstance(结局,dict) else 结局.failure
        return {'output':输出,'stopReason':'error','diagnostic':str(运行失败('turn',失败类))}
    raise ValueError('OAR 运行结局种类不认识：'+repr(结局))

def 发布运行(会话:object,提示:str,请求:object,规格:运行规格)->object:
    '会话已经打开之后发布句柄。回合在后台等对端，结果门闩给管理器等'
    消息表={}
    状态={'流文本':'','阶段':'running','已试释放':False,'释放值':None,'释放错误':None}
    结果门=未来()#一次写入，没有链式结算
    def 收集输出()->list:
        '有消息标识时取最后一条非空消息，否则用拼接的根文本'
        答复=状态['流文本']
        for 文本 in 消息表.values():
            if len(文本)>0:
                答复=文本
        if len(答复)==0:
            return []
        return [{'type':'text','text':答复}]
    def 释放()->object:
        '同一份释放。失败也只处置一次，再次调用重新抛出'
        if not 状态['已试释放']:
            状态['已试释放']=True#先占住，避免重入再处置
            try:
                状态['释放值']=释放会话(会话,规格)
            except Exception as 错误:
                状态['释放错误']=错误
        if 状态['释放错误'] is not None:
            raise 状态['释放错误']
        return 状态['释放值']
    def 收到事件(事件:object):
        '只累计根智能体的文本增量'
        会话标识值=事件['sessionId'] if isinstance(事件,dict) else 事件.sessionId
        路径=事件['agentPath'] if isinstance(事件,dict) else 事件.agentPath
        种类=事件['kind'] if isinstance(事件,dict) else 事件.kind
        if 会话标识值!=会话.id or len(路径)!=0 or 种类!='text_delta':
            return
        文本=事件['text'] if isinstance(事件,dict) else 事件.text
        状态['流文本']=状态['流文本']+文本
        消息标识=事件['messageId'] if isinstance(事件,dict) else getattr(事件,'messageId',None)
        if 消息标识 is not None:
            消息表[消息标识]=消息表.get(消息标识,'')+文本
    退订=会话.events(收到事件,{'cursor':{'sessionId':会话.id,'afterSeq':-1}})#afterSeq 为 -1 表示从开头订阅
    def 跑回合()->dict:
        '提交提示并等到回合结束。失败直接抛出'
        输入标识=str(uuid.uuid4())
        接纳=会话.prompt(提示,{'inputId':输入标识})
        种类=接纳['kind'] if isinstance(接纳,dict) else 接纳.kind
        if 种类=='rejected':
            拒绝码=接纳['code'] if isinstance(接纳,dict) else 接纳.code
            return {'output':收集输出(),'stopReason':'error','diagnostic':str(运行失败('turn',拒绝码))}
        序号=接纳['seq'] if isinstance(接纳,dict) else 接纳.seq
        结局=等待回合结束(会话,序号,输入标识)
        return 完成回合(结局,收集输出())
    def 收集诊断()->str:
        '失败且没有原生原因时的安全摘要'
        return str(运行失败('turn','unknown'))
    def 收尾():
        '摘掉事件订阅'
        if callable(退订):
            退订()
        if 状态['阶段']=='running':
            状态['阶段']='settled'
    def 工作者():
        '后台跑回合。结算把尝试失败压成结果，门闩只放开一次'
        try:
            零件={'attempt':跑回合,'collectOutput':收集输出,'collectDiagnostic':收集诊断,'onError':规格.出错}
            结果门.set_result(跑结果工具.结算(零件))
        except BaseException as 错误:
            结果门.set_exception(错误)
        finally:
            收尾()#退订失败也不能卡住管理器
    线程(target=工作者,daemon=True).start()
    def 拆除()->object:
        '先释放会话。释放失败直接抛出；释放成功则等到回合结果'
        释放()
        return 结果门.result()
    句柄零件={'id':会话标识(str(uuid.uuid4())),'result':结果门,'teardown':拆除}
    return 跑结果工具.发布句柄(句柄零件)

def 会话选项(规格:运行规格,工作目录:object)->dict:
    '把部署设置收成 OAR 会话选项。线上键保持英文'
    选项={'cwd':工作目录,'env':环境覆盖(规格.环境),'launchArgs':list(规格.启动参数)}
    if 规格.模型 is not None:
        选项['model']=规格.模型
    if 规格.力度 is not None:
        选项['effort']=规格.力度
    return 选项

def 启动运行(请求:object,规格:运行规格)->object:
    '打开一个 OAR 会话并返回一次性运行。启动在调用线程做完，失败直接抛出'
    #没有安装探测，或探测失败，都算 installation
    提示=文本任务(请求.提示)
    工作目录=工作目录工具.断言可用('subagent-oar','child cwd',请求.工作目录)
    探测=getattr(规格.运行时,'installation',None)
    if 探测 is None:
        安装=None
    else:
        try:
            安装=探测({'env':环境覆盖(规格.环境)})
        except Exception as 错误:
            失败对象=运行失败('installation','unknown',错误)
            报告失败(规格,失败对象)
            raise 失败对象
    if 安装 is None:
        raise 运行失败('installation','unsupported')
    种类=安装['kind'] if isinstance(安装,dict) else 安装.kind
    if 种类=='unsupported':
        raise 运行失败('installation','unsupported')
    if 种类=='not_found':
        raise 运行失败('installation','not-found')

    #打开会话失败算 startup
    try:
        会话=规格.运行时.session(安装,会话选项(规格,工作目录))
    except Exception as 错误:
        失败对象=运行失败('startup','unknown',错误)
        报告失败(规格,失败对象)
        raise 失败对象

    #发布失败时释放已打开的会话，但启动错误仍然向外抛
    try:
        return 发布运行(会话,提示,请求,规格)
    except Exception as 错误:
        失败对象=运行失败('startup','unknown',错误)
        报告失败(规格,失败对象)
        try:
            释放会话(会话,规格)
        except Exception as 释放错误:
            raise 失败对象 from 释放错误#dispose 失败留在因果链上，不替换启动失败
        raise 失败对象
