'一次性直接跑完一个根智能体'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os,uuid,json,math
lazy from dataclasses import dataclass as 数据类
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...内核.智能体 import 模型选择工具,模型选择持有,模型选择
lazy from ...模型后端.llm import 消息工具

lazy from ...内核.会话 import 会话标识
lazy from ...会话检索.会话查询 import 会话不存在
lazy from ..嵌入式 import 模型选项
lazy from .异常 import 命令行应用错误
lazy from .进程流 import 内部流
lazy from .json流 import (
    约束json工具,投影选项,投影句柄,最大字符串字节,步用量,非有限标记,
    流用量工具,用量累加工具,编码行工具,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件

__all__=['CLI运行器插件','CLI运行配置','内部流']


class CLI运行配置(BaseModel):
    '一次性运行器的任务与输出模式。三者都可缺席，缺席时从命令行或标准输入取'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    任务:str|None=Field(None,alias='task',description='任务文本，- 表示从标准输入读')
    会话标识:str|None=Field(None,alias='sessionId',description='要收养的已有会话；省略则新建')
    输出json:bool=Field(False,alias='json',description='是否把运行投影成 JSON 行')


@数据类(frozen=True)
class 助手汇总:
    '一段已拥有区间里最后的助手文本与回合结局'
    文本:str
    原因:object

@数据类(frozen=True)
class 失败记录:
    '一次智能体失败，以及当时的日志长度'
    错误:object
    偏移:int

@数据类(eq=False)
class 失败格:
    '两路监听原地改的这一轮失败'
    记录:object=None

@数据类(frozen=True)
class 进程出入:
    '这一次运行的标准输出、标准错误与退出函数'
    标准输出:object
    标准错误:object
    退出:object


class 句柄工具:
    '从句柄或带等到的值取出结果'

    @staticmethod
    def 阻塞等到(值:object)->object:
        '有等到就阻塞到结算，否则原样返回'
        等到=getattr(值,'等到',None)
        if callable(等到):
            return 等到()
        return 值

    @staticmethod
    def 获取智能体(句柄:object)->object:
        '从已发表句柄取出智能体'
        return 句柄.智能体


class 会话日志工具:
    '按序号交出已捕获会话日志'

    @staticmethod
    def 活事件(会话:会话,诊断:str):
        '按序号交出已捕获日志；缺号则失败'
        长度=会话.seq
        事件列表=会话.snapshotEvents(0,长度)
        if len(事件列表)!=长度:
            raise 命令行应用错误(诊断+'读不到序号，已捕获长度 '+str(长度))
        for 序号,事件 in enumerate(事件列表):
            if 事件.序号!=序号:
                raise 命令行应用错误(诊断+'读不到序号 '+str(序号)+'，已捕获长度 '+str(长度))
            yield 事件


class 会话收养工具:
    '判断会话能否被一次性运行器收养'

    @staticmethod
    def 断言可收养(头:dict,事件列表:object,会话标识值:str,工作目录:str):
        '拒绝一次性运行器不得收养的会话'
        预设=头['agentPreset'] if 'agentPreset' in 头 else None
        for 事件 in 事件列表:
            if 事件.类型!='agent-preset/selected':
                continue
            数据=事件.数据
            选中=数据['agentPreset'] if 'agentPreset' in 数据 else None
            if not isinstance(选中,str) or 选中=='':
                raise 命令行应用错误('会话 "'+会话标识值+'" 记录了畸形的 agent-preset/selected 事件，无法收养')
            预设=选中
        if 预设 is not None:
            raise 命令行应用错误('会话 "'+会话标识值+'" 运行在智能体预设 "'+预设+'" 下，一次性运行器不组合该预设')
        if 头.get('origin')=='subagent' or 头.get('parentSession') is not None:
            raise 命令行应用错误('会话 "'+会话标识值+'" 是子智能体或分叉会话，不能在这里直接跑')
        if 'cwd' not in 头 or 头['cwd'] is None:
            raise 命令行应用错误('会话 "'+会话标识值+'" 没有记录工作目录，无法收养')
        if 头['cwd']!=工作目录:
            raise 命令行应用错误('会话 "'+会话标识值+'" 记录的工作目录与当前进程工作目录不一致')


class CLI运行器插件:
    '挂载一次性直接运行器'
    依赖=['agentDefaultModel','agents','sessions']
    可选依赖=['fs','subagents']#无文件系统用进程当前目录；无子智能体服务不等子体
    Config=CLI运行配置

    def __init__(自身,上下文:上下文,配置值:CLI运行配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '树就绪后跑这一次任务；失败写成退出码 1'
        上下文=自身.上下文
        配置值=自身.配置值
        退出=上下文.获取服务('appExit')
        if 退出 is None:
            raise 命令行应用错误('headless-runner: 启动器必须在插件树挂载前提供 ctx.appExit')
        出入=进程出入(内部流.标准输出,内部流.标准错误,退出)
        json模式=配置值.输出json
        try:
            #等加载器落定；智能体、默认模型和会话缺一就直接返回
            加载器=上下文.获取服务('loader')
            if 加载器 is not None:
                加载器.等待()
            智能体服务=上下文.获取服务('agents')
            默认模型=上下文.获取服务('agentDefaultModel')
            会话服务=上下文.获取服务('sessions')
            if 智能体服务 is None or 默认模型 is None or 会话服务 is None:
                return
            #空白 sessionId 拒绝；任务缺席或为 `-` 时改从标准输入读
            会话标识原文=配置值.会话标识
            if 会话标识原文 is not None and 会话标识原文.strip()=='':
                raise 命令行应用错误('headless-runner: sessionId 不能为空白')
            任务原文=配置值.任务
            if 任务原文 is None or 任务原文=='-':
                任务=内部流.读取标准输入()
            else:
                任务=任务原文
            if 任务.strip()=='':
                raise 命令行应用错误('必须提供任务，例如：dsh --profile headless "run the tests"')
            选择=默认模型.当前选择()
            def 安装(智能体上下文:上下文):
                '安装当前选择引用'
                模型选择工具.安装模型选择(智能体上下文,模型选择持有(模型选择(选择.提供方,选择.模型,选择.推理力度)))
            智能体选项=模型选项(选择.提供方,选择.模型)
            标识=会话标识(会话标识原文 if 会话标识原文 is not None else 'session-'+str(uuid.uuid4()))
            #工作目录来自文件系统服务，否则用进程当前目录
            文件系统=上下文.获取服务('fs',False)
            if 文件系统 is None:
                工作目录=os.getcwd()
            else:
                工作目录=文件系统.进程路径(句柄工具.阻塞等到(文件系统.解析('.')))
            #没有 sessionId 就新建，有则收养；空闲后再查一次头
            if 会话标识原文 is None:
                句柄=句柄工具.阻塞等到(智能体服务.创建({
                    'sessionId':标识,
                    'meta':{'cwd':工作目录},
                    'agentOptions':智能体选项.成字典(),
                    'setup':安装,
                }))
                智能体=句柄工具.获取智能体(句柄)
            else:
                if 上下文.获取服务('sessionPersistence',False) is None:
                    raise 命令行应用错误('无头 --session-id 需要 sessionPersistence 服务；会话无法在本进程存活')
                查询=上下文.获取服务('sessionQuery',False)
                if 查询 is None:
                    raise 命令行应用错误('无头 --session-id 需要 sessionQuery 服务；dsh-base 提供该服务')
                活着=智能体服务.获取(标识)
                if 活着 is not None:
                    会话收养工具.断言可收养(活着.session.header,会话日志工具.活事件(活着.session,'无头收养'),标识,工作目录)
                    raise 命令行应用错误('会话 "'+标识+'" 已在本进程活着，一次性运行器不能独占运行区间')
                try:
                    观测=查询.observeSession(标识)
                    try:
                        会话收养工具.断言可收养(观测.会话头,观测.事件,标识,工作目录)
                        句柄=句柄工具.阻塞等到(智能体服务.恢复({
                            'resumeSessionId':标识,
                            'agentOptions':智能体选项.成字典(),
                            'setup':安装,
                        }))
                        智能体=句柄工具.获取智能体(句柄)
                        会话收养工具.断言可收养(智能体.session.header,会话日志工具.活事件(智能体.session,'无头收养'),标识,工作目录)
                    finally:
                        观测.关闭()
                except 会话不存在:
                    raise 命令行应用错误('会话 "'+标识+'" 不存在；省略 --session-id 以开始新会话')
            智能体.等到空闲()
            if 会话标识原文 is not None:
                会话收养工具.断言可收养(智能体.session.header,会话日志工具.活事件(智能体.session,'无头收养'),标识,工作目录)
            #JSON 模式投影到标准输出，否则把推理写到标准错误
            起始=智能体.session.seq
            json模式=配置值.输出json
            if json模式:
                选项=投影选项(工作目录=工作目录)
                汇=出入.标准输出
                最大串=最大字符串字节 if 选项.最大串字节 is None else 选项.最大串字节
                已拆除=False
                当前步=步用量(None,True)

                def 写入一行(事件:dict):
                    '写一行约束后的事件'
                    汇.write(约束json工具.约束json行(事件,最大串)+'\n')

                def 会话事件(派发对象:object,会话:object,事件:会话事件):
                    '只投影本智能体会话上的已提交事件'
                    nonlocal 当前步
                    if 会话 is not 智能体.session:
                        return
                    种类=事件.类型
                    数据=事件.数据
                    #回合和步的开始只写状态行
                    if 种类=='turn/start':
                        写入一行({'type':'status','phase':'turn_start','turn':数据['turn']})
                        return
                    if 种类=='step/start':
                        写入一行({'type':'status','phase':'step_start','turn':数据['turn'],'step':数据['step']})
                        return
                    #尝试和已提交消息都把用量累进当前步
                    if 种类=='assistant/attempt':
                        流=数据['stream'] if 'stream' in 数据 else None
                        当前步=用量累加工具.累加用量(当前步,流用量工具.流用量(流))
                        return
                    if 种类=='assistant/message':
                        用量=数据['usage'] if 'usage' in 数据 else None#显式用量，含空对象
                        if 用量 is None:
                            用量=流用量工具.流用量(数据['stream'] if 'stream' in 数据 else None)#没有用量才看流
                        当前步=用量累加工具.累加用量(当前步,用量)
                        内容=数据['message']['content'] if 'message' in 数据 and 'content' in 数据['message'] else []
                        for 内容块 in 内容:
                            if 内容块['type']=='reasoning':
                                写入一行({'type':'thinking','text':内容块['text']})
                            elif 内容块['type']=='text':
                                写入一行({'type':'text','text':内容块['text']})
                        return
                    #步结束只在用量完整时公布，然后清零
                    if 种类=='step/end':
                        用量=当前步.用量
                        完整=当前步.完整
                        当前步=步用量(None,True)
                        载荷={'type':'status','phase':'step_end','turn':数据['turn'],'step':数据['step']}
                        if 完整 and 用量 is not None:
                            载荷['usage']=用量
                        写入一行(载荷)
                        return
                    if 种类=='turn/end':
                        写入一行({'type':'status','phase':'turn_end','turn':数据['turn'],'reason':数据['reason']})
                        return
                    if 种类=='tool/call':
                        原文=数据['arguments']
                        if 原文=='':
                            解析后={}
                        else:
                            见到=非有限标记()
                            try:
                                解析=json.loads(原文)
                                def 扫(值:object):
                                    '扫非有限'
                                    if isinstance(值,float) and not math.isfinite(值):
                                        见到.有非有限=True
                                    elif isinstance(值,dict):
                                        for 元素 in 值.values():
                                            扫(元素)
                                    elif isinstance(值,list):
                                        for 元素 in 值:
                                            扫(元素)
                                扫(解析)
                                解析后=原文 if 见到.有非有限 else 解析
                            except (json.JSONDecodeError,ValueError,TypeError):
                                解析后=原文
                        写入一行({
                            'type':'tool_call',
                            'callId':数据['callId'],
                            'tool':数据['name'],
                            'input':解析后,
                        })
                        return
                    #非 append 是压缩替换过的历史，不投影
                    if 种类=='tool/result':
                        if 事件.表面操作!='append':
                            return
                        消息=数据['message']
                        文本=''
                        for 内容块 in 消息['content']:
                            if 内容块['type']=='text' and 'text' in 内容块 and isinstance(内容块['text'],str):
                                文本=文本+内容块['text']
                        写入一行({
                            'type':'tool_result',
                            'callId':消息['toolCallId'],
                            'status':'error' if 消息.get('isError') is True else 'completed',
                            'result':文本,
                        })
                        return

                投影工作目录=选项.工作目录#显式目录，含空串
                if 投影工作目录 is None:
                    投影工作目录=os.getcwd()
                #先写 session 开场行，再订阅后续事件
                写入一行({'type':'session','sessionId':智能体.id,'cwd':投影工作目录})
                停止会话=上下文.监听('session/event',会话事件)

                def 收场(文本:str):
                    '写入一行终局 final；答案不做截断'
                    nonlocal 已拆除
                    if 已拆除:
                        return
                    汇.write(编码行工具.编码行({'type':'final','text':文本})+'\n')

                def 拆除投影():
                    '停止观察会话'
                    nonlocal 已拆除
                    已拆除=True
                    停止会话()

                投影=投影句柄(收场,拆除投影)
            else:
                投影=None
            if 投影 is not None:
                停推理=None
            else:
                打开=False
                以换行结束=True
                标准错误=出入.标准错误

                def 关闭():
                    '结束未终止的推理行'
                    nonlocal 打开,以换行结束
                    if not 打开:
                        return
                    if not 以换行结束:
                        标准错误.write('\n')
                    打开=False
                    以换行结束=True

                def 帧处理(派发对象:object,载荷:dict):
                    '只投影本智能体的助手流帧'
                    nonlocal 打开,以换行结束
                    if 载荷['agent'] is not 智能体:
                        return
                    帧=载荷['frame']
                    #帧的开始和结束都先收起未写完的推理行
                    if 帧['type']=='start' or 帧['type']=='end':
                        关闭()
                        return
                    帧块=帧['chunk']
                    种类=帧块['type']
                    #推理增量：第一次写出标题，空文本不打开
                    if 种类=='reasoning-delta':
                        if 帧块['text']=='':
                            return
                        if not 打开:
                            标准错误.write('dsh: 推理:\n')
                            打开=True
                        标准错误.write(帧块['text'])
                        以换行结束=帧块['text'].endswith('\n')
                        return
                    #非推理块的边界、正文和工具增量都结束推理行；用量帧忽略
                    if 种类=='block-start':
                        if 帧块['blockType']!='reasoning':
                            关闭()
                        return
                    if 种类=='block-end':
                        if 帧块['block']['type']!='reasoning':
                            关闭()
                        return
                    if 种类=='usage':
                        return
                    if 种类 in ('text-delta','tool-call-delta','finish'):
                        关闭()
                        return
                    raise ValueError('助手流帧块类型不认识：'+repr(帧块))

                拆除订阅=上下文.监听('agent/assistant-stream',帧处理)
                def 拆除():
                    '退订并关上未终止行'
                    拆除订阅()
                    关闭()
                停推理=拆除
            #记下失败；不早于该点的 turn/end 再清掉
            失败箱=失败格()
            def 记错误(派发对象:object,载荷:object):
                '记下本智能体的失败和当时的日志长度。第一参是作用域载体'
                if isinstance(载荷,dict) and 载荷.get('agent') is 智能体:
                    失败箱.记录=失败记录(载荷.get('error'),智能体.session.seq)
            def 记终局(派发对象:object,会话:object,事件:会话事件):
                '失败之后的回合结束清掉这次失败'
                失败=失败箱.记录
                if 失败 is None or 会话 is not 智能体.session:
                    return
                if 事件.类型=='turn/end' and 事件.序号>=失败.偏移:
                    失败箱.记录=None
            停错误=上下文.监听('agent/error',记错误)
            停终局=上下文.监听('session/event',记终局)
            try:
                #发出用户消息，并等到空闲且没有待收子体
                try:
                    智能体.后续(消息工具.创建用户消息({
                        'content':[{'type':'text','text':任务}],
                        'source':{'kind':'user'},
                    }))
                    子体服务=上下文.获取服务('subagents',False)
                    while True:
                        智能体.等到空闲()
                        空闲序号=智能体.session.seq
                        看到子=False
                        if 子体服务 is not None:
                            看到子=句柄工具.阻塞等到(子体服务.等待子体(智能体)) is True
                        if not 看到子 and 智能体.状态=='idle' and 智能体.session.seq==空闲序号:
                            break
                finally:
                    if 停推理 is not None:
                        停推理()
                #冲洗后失败优先抛出；否则写出答案并按结局退出
                会话服务.冲洗(智能体.session)
                if 失败箱.记录 is not None:
                    raise 失败箱.记录.错误
                已开始=False
                文本=''
                原因=None
                #起始序号之前，以及 turn/start 之前，都不算这一段
                for 事件 in 会话日志工具.活事件(智能体.session,'无头汇总'):
                    if 事件.序号<起始:
                        continue
                    种类=事件.类型
                    if 种类=='turn/start':
                        已开始=True
                        continue
                    if not 已开始:
                        continue
                    #非空助手文本整段替换；turn/end 记下结局
                    if 种类=='assistant/message':
                        内容=事件.数据['message']['content'] if 'content' in 事件.数据['message'] else []
                        拼=''
                        for 内容块 in 内容:
                            if 内容块['type']=='text':
                                拼=拼+(内容块['text'] if 'text' in 内容块 else '')
                        if 拼!='':
                            文本=拼
                    if 种类=='turn/end':
                        原因=事件.数据['reason']
                结局=助手汇总(文本,原因)
                if 投影 is None:
                    出入.标准输出.write(结局.文本+'\n')
                else:
                    投影.收场(结局.文本)
                原因=结局.原因
                if 原因 is not None and 原因['kind']=='error':
                    错误体=原因['error']
                    出入.标准错误.write('dsh: '+str(错误体['code'])+': '+str(错误体['message'])+'\n')
                出入.退出(0 if 原因 is not None and 原因['kind']=='completed' else 1)
            finally:
                #退订两路监听，并卸下 JSON 投影
                停错误()
                停终局()
                if 投影 is not None:
                    投影.拆除()
        except Exception as 错误:
            消息=错误.args[0] if isinstance(错误,Exception) and len(错误.args)>0 else str(错误)
            if json模式:
                出入.标准输出.write(约束json工具.约束json行({'type':'error','message':消息})+'\n')
            出入.标准错误.write('dsh: '+str(消息)+'\n')
            出入.退出(1)

default=CLI运行器插件
