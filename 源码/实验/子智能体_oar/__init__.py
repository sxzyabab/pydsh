'具名的一次性子智能体提供方，背后是 OAR 的默认运行时注册表'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pydantic import BaseModel,ConfigDict,Field
lazy import threading,uuid
lazy from concurrent.futures import Future as 未来
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .运行 import 运行规格
lazy from ...子智能体.子智能体 import 无启动能力,计时界限工具,工作目录工具,跑结果工具
lazy from ...内核.会话 import 会话标识
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy from . import 环境,运行
lazy from .运行 import 运行规格,运行失败,运行工具
lazy from .环境 import 环境工具

__all__=['子智能体_oar插件','部署配置']

默认提供方名='oar'
线程=threading.Thread


class 部署配置(BaseModel):
    'OAR 提供方的部署设置。runtime 必填，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    运行时:str=Field(alias='runtime',min_length=1,description='OAR 默认注册表里的运行时名')
    提供方名:str=Field('oar',alias='providerName',min_length=1,description='登记到 subagents 的提供方名')
    模型:str|None=Field(None,alias='model',min_length=1,description='运行时模型')
    力度:str|None=Field(None,alias='effort',min_length=1,description='推理力度')
    环境:dict[str,str|None]=Field(default_factory=dict,alias='env',description='运行时环境变量')
    启动参数:tuple[str,...]=Field((),alias='launchArgs',description='运行时的启动参数')
    超时毫秒:int|None=Field(None,alias='timeoutMs',ge=1,le=定时器延迟上限毫秒,description='一次运行的上限')

class oar提供方:
    '不继承父对话的一次性 OAR 提供方'
    def __init__(自身,注册名:str,规格:运行规格):
        '记下注册名、无启动能力和运行规格'
        自身.名称=注册名
        自身.能力=无启动能力
        自身.继承父上下文=False
        自身._规格=规格

    def 启动(自身,请求:object)->object:
        '打开一次原生会话。请求里的工作目录已经由服务解析'
        规格=自身._规格
        #没有安装探测，或探测失败，都算 installation
        提示块=请求.提示
        if len(提示块)==0:
            raise ValueError('subagent-oar：一次性任务只能包含文本块')
        文本=[]
        for 内容块 in 提示块:
            if 内容块['type']!='text':
                raise ValueError('subagent-oar：一次性任务只能包含文本块')
            文本.append(内容块['text'])
        if all(len(文本项.strip())==0 for 文本项 in 文本):
            raise ValueError('subagent-oar：一次性任务不能为空')
        提示=''.join(文本)
        工作目录=工作目录工具.断言可用('subagent-oar','child cwd',请求.工作目录)
        探测=getattr(规格.运行时,'installation',None)
        if 探测 is None:
            安装=None
        else:
            try:
                安装=探测({'env':环境工具.环境覆盖(规格.环境)})
            except Exception as 错误:
                失败对象=运行失败('installation','unknown',错误)
                运行工具.报告失败(规格,失败对象)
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
            选项={'cwd':工作目录,'env':环境工具.环境覆盖(规格.环境),'launchArgs':list(规格.启动参数)}
            if 规格.模型 is not None:
                选项['model']=规格.模型
            if 规格.力度 is not None:
                选项['effort']=规格.力度
            会话=规格.运行时.session(安装,选项)
        except Exception as 错误:
            失败对象=运行失败('startup','unknown',错误)
            运行工具.报告失败(规格,失败对象)
            raise 失败对象

        #发布失败时释放已打开的会话，但启动错误仍然向外抛
        try:
            消息表={}
            状态={'流文本':'','阶段':'running','已试释放':False,'释放值':None,'释放错误':None}
            结果门=未来()#一次写入，没有链式结算
            def 收集输出()->list:
                '有消息标识时取最后一条非空消息，否则用拼接的根文本'
                答复=状态['流文本']
                for 文本项 in 消息表.values():
                    if len(文本项)>0:
                        答复=文本项
                if len(答复)==0:
                    return []
                return [{'type':'text','text':答复}]
            def 释放()->object:
                '同一份释放。失败也只处置一次，再次调用重新抛出'
                if not 状态['已试释放']:
                    状态['已试释放']=True#先占住，避免重入再处置
                    try:
                        状态['释放值']=运行工具.释放会话(会话,规格)
                    except Exception as 错误:
                        状态['释放错误']=错误
                if 状态['释放错误'] is not None:
                    raise 状态['释放错误']
                return 状态['释放值']
            def 收到事件(事件:object):
                '只累计根智能体的文本增量'
                会话标识值=事件['sessionId'] if isinstance(事件,dict) else 事件.sessionId
                路径=事件['agentPath'] if isinstance(事件,dict) else 事件.agentPath
                种类值=事件['kind'] if isinstance(事件,dict) else 事件.kind
                if 会话标识值!=会话.id or len(路径)!=0 or 种类值!='text_delta':
                    return
                文本值=事件['text'] if isinstance(事件,dict) else 事件.text
                状态['流文本']=状态['流文本']+文本值
                消息标识=事件['messageId'] if isinstance(事件,dict) else getattr(事件,'messageId',None)
                if 消息标识 is not None:
                    消息表[消息标识]=消息表.get(消息标识,'')+文本值
            退订=会话.events(收到事件,{'cursor':{'sessionId':会话.id,'afterSeq':-1}})#afterSeq 为 -1 表示从开头订阅
            def 跑回合()->dict:
                '提交提示并等到回合结束。失败直接抛出'
                输入标识=str(uuid.uuid4())
                接纳=会话.prompt(提示,{'inputId':输入标识})
                接纳种类=接纳['kind'] if isinstance(接纳,dict) else 接纳.kind
                if 接纳种类=='rejected':
                    拒绝码=接纳['code'] if isinstance(接纳,dict) else 接纳.code
                    return {'output':收集输出(),'stopReason':'error','diagnostic':str(运行失败('turn',拒绝码))}
                序号=接纳['seq'] if isinstance(接纳,dict) else 接纳.seq
                raise ModuleNotFoundError('@botiverse/oar/observe')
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
        except Exception as 错误:
            失败对象=运行失败('startup','unknown',错误)
            运行工具.报告失败(规格,失败对象)
            try:
                运行工具.释放会话(会话,规格)
            except Exception as 释放错误:
                raise 失败对象 from 释放错误#dispose 失败留在因果链上，不替换启动失败
            raise 失败对象

class 子智能体_oar插件:
    '用 OAR 默认注册表里的一个运行时登记提供方'
    依赖=['subagents']
    Config=部署配置

    def __init__(自身,上下文:上下文,配置值:部署配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '启动时用默认注册表里的运行时登记提供方'
        上下文=自身.上下文
        部署=自身.配置值
        raise ModuleNotFoundError('@botiverse/oar')
        运行时=部署.运行时
        超时毫秒=部署.超时毫秒
        提供方名=部署.提供方名
        if 超时毫秒 is not None:
            计时界限工具.断言正有限('subagent-oar','timeoutMs',超时毫秒)
            if 超时毫秒>定时器延迟上限毫秒:
                raise ValueError('subagent-oar：timeoutMs 不能大于 '+str(定时器延迟上限毫秒))
        def 出错(错误:object,停止原因:str):
            '只把安全摘要写进日志。原生原因留在错误对象上'
            if 停止原因!='error':
                return
            上下文.日志.警告('subagent-oar "%s": %s',提供方名,错误)
        规格=运行规格(
            运行时,
            部署.环境,
            部署.启动参数,
            部署.模型,
            部署.力度,
            超时毫秒,
            出错,
        )
        上下文.subagents.登记提供方(oar提供方(提供方名,规格))

default=子智能体_oar插件
