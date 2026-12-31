'''Codex 钩子桥。钩子点是 PreToolUse、PostToolUse、SessionStart、UserPromptSubmit、Stop。
标准错误摘要上限是写入 hook/result 的 stderr 截断字节数。纯标准输出当上下文表示把干净的非 JSON stdout 当成附加上下文。
'''
from __future__ import annotations
lazy import json,os,time,threading
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...模型后端.llm import 消息工具
lazy from ..钩子协议 import (
    钩子事件工具,
    分离运行工具,
    默认钩子超时毫秒,
    默认标准错误摘要最大字节,
    匹配器工具,
    合并工具,
    运行器工具,
    运行选项,
    钩子调用,
    钩子结果记录,
    钩子输出,
    命令钩子,
    匹配组,
)
lazy from . import (
    配置,
    异常,
)
lazy from .配置 import 科德克斯事件表,跳过钩子,科德克斯解析结果,配置对象工具
if 仅类型检查:
    from ...依赖.cordis import 上下文

插件来源={'kind':'hooks-codex'}
处理器计数=0

lazy from .异常 import 钩子codex错误

class 轮次工具:
    '智能体日志上的打开轮次号'
    @staticmethod
    def 最后轮次(智能体:object)->int:
        '智能体日志里最后一个打开轮次号；没有智能体则为 0。智能体是对象'
        if 智能体 is None:
            return 0
        for 事件 in reversed(list(智能体.session.events)):
            if 事件.类型=='turn/start':
                数据=事件.数据
                if 'turn' not in 数据 or 数据['turn'] is None:
                    return 0
                return 数据['turn']
        return 0


class 内容块工具:
    '钩子载荷携带的内容块文本'
    @staticmethod
    def 拼接块文本(内容:object)->str:
        '把内容块摊成钩子载荷携带的文本（常见情况）。内容是块 dict 列表'
        文本片段=[]
        内容块列表=内容 if 内容 is not None else []
        for 内容块 in 内容块列表:
            if 内容块['type']=='text':
                文本片段.append(内容块['text'] if 'text' in 内容块 and 内容块['text'] is not None else '')
        return ''.join(文本片段)


class 命令参数工具:
    '工具调用参数里的 command 字符串'
    @staticmethod
    def 命令参数(参数:object)->str:
        '从工具调用的已解析参数 dict 里读取 command 字符串，否则 \'\''
        if isinstance(参数,dict) and 'command' in 参数 and isinstance(参数['command'],str):
            return 参数['command']
        return ''


class 载荷工具:
    'Codex 钩子方言载荷'
    @staticmethod
    def 共用载荷(上下文:上下文,智能体:object,事件:str,模型:str)->dict:
        '每份 Codex 载荷上的公共字段（没有 turn_id）。智能体是对象或 None'
        if 智能体 is None:
            文本记录路径=None#保留 Codex 的 string|null
            会话号=''
            工作目录=os.getcwd()
        else:
            会话头=智能体.session.header
            会话号=会话头['id'] if 'id' in 会话头 and 会话头['id'] is not None else ''
            if 'cwd' in 会话头 and 会话头['cwd'] is not None and 会话头['cwd']!='':#空串 cwd 视为无，回落进程 cwd（原 ||）
                工作目录=会话头['cwd']
            else:
                工作目录=os.getcwd()
            定位=None
            持久化=上下文.获取服务('sessionPersistence',False)
            if 持久化 is not None:
                定位=持久化.定位(头)#同步返回 dict 或 None
            if 定位 is not None and 'path' in 定位:
                文本记录路径=定位['path']
            else:
                文本记录路径=None
        return {
            'session_id':会话号,
            'transcript_path':文本记录路径,
            'cwd':工作目录,
            'hook_event_name':事件,
            'model':模型,
            'permission_mode':'default',
        }

    @staticmethod
    def 轮次共用载荷(上下文:上下文,智能体:object,事件:str,模型:str)->dict:
        '公共字段加 turn_id，给轮次作用域事件（PreToolUse/PostToolUse/UserPromptSubmit/Stop）'
        载荷=载荷工具.共用载荷(上下文,智能体,事件,模型)
        载荷['turn_id']=str(轮次工具.最后轮次(智能体))
        return 载荷


class 钩子codex配置(BaseModel):
    'Codex 钩子桥的部署配置。configPath 必填，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    配置路径:str=Field(alias='configPath',min_length=1,description='hooks 配置文件路径')
    模型:str=Field('',alias='model',description='每份载荷上盖的模型名')
    默认超时毫秒:int=Field(默认钩子超时毫秒,alias='defaultTimeoutMs',gt=0,description='一条钩子的默认超时')
    标准错误摘要上限:int=Field(默认标准错误摘要最大字节,alias='stderrSummaryMaxChars',gt=0,description='写进钩子结果的标准错误截断字节数')

class 钩子codex插件:
    '读或解析失败只记日志，不登记任何钩子'
    依赖=['shell']
    可选依赖=['sessionPersistence']#定位文本记录；没有就只按头里给的信息走
    Config=钩子codex配置

    def __init__(自身,上下文:上下文,配置值:钩子codex配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        #上限和超时取自已校验配置
        上下文=自身.上下文
        配置值=自身.配置值
        标准错误摘要上限=配置值.标准错误摘要上限
        默认超时=配置值.默认超时毫秒
        配置路径=配置值.配置路径
        可跑配置={}

        #配置读或解析失败时只记一条日志并返回，监听器不会装上。
        try:
            with open(配置路径,'r',encoding='utf-8') as 文件:
                原始=json.loads(文件.read())
            配置={}
            跳过记录=[]
            根=配置对象工具.当作对象(原始)
            if 根 is None:
                解析结果=科德克斯解析结果(配置,tuple(跳过记录))
            else:
                if 'hooks' in 根:
                    钩子图=配置对象工具.当作对象(根['hooks'])
                else:
                    钩子图=None
                if 钩子图 is None:
                    钩子图=根
                for 事件 in 科德克斯事件表:
                    if 事件 not in 钩子图:
                        continue
                    原始组列表=钩子图[事件]
                    if not isinstance(原始组列表,list):
                        continue
                    组列表=[]
                    for 原始组 in 原始组列表:
                        组=配置对象工具.当作对象(原始组)
                        if 组 is None or 'hooks' not in 组 or not isinstance(组['hooks'],list):
                            continue
                        命令列表=[]
                        for 原始钩子 in 组['hooks']:
                            钩子=配置对象工具.当作对象(原始钩子)
                            if 钩子 is None:
                                continue
                            if 'type' in 钩子 and isinstance(钩子['type'],str):
                                类型=钩子['type']
                            else:
                                类型='command'
                            if 类型!='command':
                                跳过记录.append(跳过钩子(事件,'unsupported "'+类型+'" hook'))
                                continue
                            if 'async' in 钩子 and 钩子['async'] is True:
                                跳过记录.append(跳过钩子(事件,'async hook'))
                                continue
                            if 'command' not in 钩子 or not isinstance(钩子['command'],str):
                                continue
                            超时秒=None
                            if 'timeout' in 钩子 and isinstance(钩子['timeout'],(int,float)) and not isinstance(钩子['timeout'],bool):
                                超时秒=float(钩子['timeout'])
                            elif 'timeoutSec' in 钩子 and isinstance(钩子['timeoutSec'],(int,float)) and not isinstance(钩子['timeoutSec'],bool):
                                超时秒=float(钩子['timeoutSec'])
                            命令列表.append(命令钩子(钩子['command'],超时秒))
                        if len(命令列表)==0:
                            continue
                        if 事件=='UserPromptSubmit' or 事件=='Stop':
                            匹配器=None
                        elif 'matcher' in 组 and isinstance(组['matcher'],str):
                            匹配器=组['matcher']
                        else:
                            匹配器=None
                        诊断=匹配器工具.诊断匹配器(匹配器,'codex')
                        if 诊断 is not None:
                            raise SyntaxError(诊断+' 于事件 '+repr(事件))
                        组列表.append(匹配组(tuple(命令列表),匹配器))
                    if len(组列表)>0:
                        配置[事件]=tuple(组列表)
                解析结果=科德克斯解析结果(配置,tuple(跳过记录))
            可跑配置=解析结果.配置
            for 跳过 in 解析结果.跳过:
                上下文.日志.警告('hooks-codex: skipping '+跳过.原因+' on '+跳过.事件+' (only sync command hooks run)')
        except (OSError,json.JSONDecodeError,UnicodeDecodeError,SyntaxError,TypeError,ValueError) as 错误:
            上下文.日志.警告('hooks-codex: could not load hook config "'+str(配置路径)+'": '+str(错误)+' — no hooks registered')
            return

        #模型名盖到每份载荷上，拆除时排空还在跑的分离钩子。
        模型=配置值.模型
        分离=分离运行工具.创建分离运行()
        def 取得排空()->可调用:
            '登记拆除时排空分离钩子运行'
            return 分离.排空在飞运行
        上下文.副作用(取得排空,'hooks-codex: drain detached hook runs')

        def 执行钩子点(钩子点:str,匹配主体:object,载荷:dict,选项:dict)->object:
            '跑并折合一个已配置的 Codex 钩子点。传入轮次时，在该未关闭轮次里记录钩子调用/结果对。分离生命周期点省略这对事件。选项是 dict'
            #智能体、轮次和会话工作目录先从选项里取好，后面每条命令都用。
            组列表=可跑配置[钩子点] if 钩子点 in 可跑配置 else ()
            输出列表=[]
            智能体=选项['agent'] if 'agent' in 选项 else None
            轮次=选项['turn'] if 'turn' in 选项 else None
            纯标准输出当上下文=选项['plainStdoutAsContext'] is True if 'plainStdoutAsContext' in 选项 else False
            工作目录=None
            if 智能体 is not None:
                会话头=智能体.session.header
                if 'cwd' in 会话头:
                    工作目录=会话头['cwd']

            #Codex 在这里把匹配器当正则，未命中的组不会执行。
            for 组 in 组列表:
                匹配器=组.匹配器
                if not 匹配器工具.判断匹配命中(匹配器,匹配主体,'codex'):
                    continue
                for 钩子 in 组.钩子:
                    global 处理器计数
                    处理器计数+=1
                    处理器标识='codex:'+钩子点+':'+str(处理器计数)
                    会话=智能体.session if 智能体 is not None else None
                    if 会话 is not None and 轮次 is not None:
                        钩子事件工具.追加钩子调用(会话,钩子调用(轮次,钩子点,'codex',处理器标识,匹配器))
                    本次选项=运行选项(载荷,默认超时,False,钩子点,工作目录,None)#Codex 写 stdin 不加末尾换行
                    def 获取单调纳秒()->int:
                        '单调时钟纳秒，供钩子时长计量'
                        return time.perf_counter_ns()
                    运行结果=运行器工具.执行钩子(上下文.shell,钩子,本次选项,获取单调纳秒)
                    输出=运行结果.输出
                    时长=运行结果.时长毫秒

                    #干净的非 JSON 标准输出在这里补成附加上下文，系统消息只记警告。
                    if (纯标准输出当上下文 is True
                        and 输出.退出码==0
                        and 输出.附加上下文 is None
                        and isinstance(输出.标准输出,str)
                        and len(输出.标准输出)>0
                        and not 输出.标准输出.startswith('{')):
                        输出=钩子输出(
                            输出.退出码,输出.标准错误,输出.标准输出,输出.判定,输出.原因,
                            输出.继续,输出.停止原因,输出.系统消息,输出.钩子事件名,
                            输出.标准输出,输出.更新输入,
                        )
                    输出列表.append(输出)
                    if 输出.系统消息 is not None:
                        上下文.日志.警告('hooks-codex: '+钩子点+' hook emitted a systemMessage, which is not yet surfaced (ignored)')
                    if 会话 is not None and 轮次 is not None:
                        钩子事件工具.追加钩子结果(会话,钩子结果记录(轮次,钩子点,处理器标识,输出,标准错误摘要上限,时长))
            return 合并工具.合并钩子输出(输出列表)

        def 从合并获取上下文(合并:object)->object:
            '从钩子输出组装附加模型上下文；空则返回 None'
            附加=合并.附加上下文
            if 附加 is None:
                return None
            if len(附加)==0:
                return None
            内容=[{'type':'text','text':文本} for 文本 in 附加]
            return 消息工具.创建用户消息({'content':内容,'source':插件来源})

        def 前置上下文(本桥:object,下游列表:object)->list:
            '前置一条上下文，不压平来源字段或其他下游元数据'
            后列=下游列表 if 下游列表 is not None else []
            return [本桥]+list(后列)

        def 智能体已创建监听(派发对象:object,载荷:dict):
            '智能体创建时跑 SessionStart 并等完。载荷是 dict'
            智能体=载荷['agent']
            来源=载荷['source']
            def 任务():
                '跑 SessionStart 并注入'
                try:
                    会话载荷=载荷工具.共用载荷(上下文,智能体,'SessionStart',模型)
                    会话载荷['source']=来源
                    合并=执行钩子点('SessionStart',来源,会话载荷,{
                        'agent':智能体,
                        'plainStdoutAsContext':True,
                    })
                    上下文消息=从合并获取上下文(合并)
                    if 上下文消息 is not None:
                        智能体.注入(上下文消息)
                except Exception as 错误:
                    上下文.日志.警告('hooks-codex: SessionStart hook failed: '+str(错误))
            完成=threading.Event()#本条创建边落地
            def 执行链():
                '执行并落地'
                try:#钩子失败已在任务里记下
                    任务()
                finally:#成败都算落地
                    分离.标记落地(完成)
            分离.登记在飞运行(完成)#纳入拆除排空
            threading.Thread(target=执行链, daemon=True).start()
        上下文.监听('agent/created',智能体已创建监听)

        def 预步骤监听(派发对象:object,载荷:dict,下一步:可调用)->dict:
            'UserPromptSubmit → PreStepDecision。Codex 支持拒绝，不支持改写或询问。载荷是 dict'
            #没有步进消息就不跑钩子，直接把这一步交给下游。
            消息列表=载荷['messages'] if 'messages' in 载荷 else []
            if 消息列表 is None:
                消息列表=[]
            if len(消息列表)==0:
                return 下一步()
            内容=[]
            for 消息 in 消息列表:
                内容块列表=消息['content'] if 'content' in 消息 else []
                if 内容块列表 is None:
                    内容块列表=[]
                内容.extend(list(内容块列表))

            #内容摊平之后，按空匹配主体跑 UserPromptSubmit。
            智能体=载荷['agent'] if 'agent' in 载荷 else None
            提示载荷体=载荷工具.共用载荷(上下文,智能体,'UserPromptSubmit',模型)
            提示载荷体['turn_id']=str(载荷['turn'] if 'turn' in 载荷 else None)
            提示载荷体['prompt']=内容块工具.拼接块文本(内容)
            合并=执行钩子点('UserPromptSubmit','',提示载荷体,{
                'agent':智能体,
                'turn':载荷['turn'] if 'turn' in 载荷 else None,
                'plainStdoutAsContext':True,
            })

            #拒绝会挡住这一步；只有下游是 enter 时才把本桥上下文接上。
            if 合并.判定=='deny':
                return {'kind':'reject'}
            下游=下一步()
            本桥=从合并获取上下文(合并)
            if 本桥 is None or 下游['kind']!='enter':
                return 下游
            下游消息=下游['messages'] if 'messages' in 下游 else []
            if 下游消息 is None:
                下游消息=[]
            return {
                'kind':'enter',
                'messages':list(下游消息)+[本桥],
            }
        上下文.监听('agent/pre-step',预步骤监听)

        def 工具前监听(派发对象:object,执行:object,下一步:可调用)->dict:
            'PreToolUse → PreToolDecision。Codex 只阻断（不兑现 allow/ask）。执行是 dict'
            智能体=执行.智能体
            轮次=轮次工具.最后轮次(智能体)
            选项={'turn':轮次}
            if 智能体 is not None:
                选项['agent']=智能体
            工具前载荷体=载荷工具.轮次共用载荷(上下文,执行.智能体,'PreToolUse',模型)
            工具前载荷体['tool_name']=执行.工具名
            工具前载荷体['tool_input']={'command':命令参数工具.命令参数(执行.参数)}
            工具前载荷体['tool_use_id']=执行.调用号
            合并=执行钩子点('PreToolUse',执行.工具名,工具前载荷体,选项)
            if 合并.判定=='deny':
                原因=合并.原因 if 合并.原因 is not None and 合并.原因!='' else '已被 PreToolUse 钩子阻断'#空串原因回落默认（原 ||）
                return {'kind':'deny','reason':原因}
            return 下一步()
        上下文.监听('tools/pre-execute',工具前监听)

        def 工具后监听(派发对象:object,执行:object,结果:dict,下一步:可调用)->dict:
            'PostToolUse → PostToolDecision（带反馈阻断，或附上上下文）。执行与结果都是 dict'
            智能体=执行.智能体
            轮次=轮次工具.最后轮次(智能体)
            选项={'turn':轮次}
            if 智能体 is not None:
                选项['agent']=智能体
            工具后载荷体=载荷工具.轮次共用载荷(上下文,执行.智能体,'PostToolUse',模型)
            工具后载荷体['tool_name']=执行.工具名
            工具后载荷体['tool_input']={'command':命令参数工具.命令参数(执行.参数)}
            工具后载荷体['tool_use_id']=执行.调用号
            工具后载荷体['tool_response']=内容块工具.拼接块文本(结果['content'] if 'content' in 结果 else None)
            合并=执行钩子点('PostToolUse',执行.工具名,工具后载荷体,选项)
            上下文消息=从合并获取上下文(合并)
            if 合并.判定=='deny':
                原因=合并.原因 if 合并.原因 is not None and 合并.原因!='' else '已被 PostToolUse 钩子阻断'#空串原因回落默认（原 ||）
                判定={
                    'kind':'block',
                    'feedback':[{'type':'text','text':原因}],
                }
                if 上下文消息 is not None:
                    判定['additionalContexts']=[上下文消息]
                return 判定
            下游=下一步()
            if 上下文消息 is None:
                return 下游
            下游上下文=下游['additionalContexts'] if 'additionalContexts' in 下游 else None
            合并下游=dict(下游)
            合并下游['additionalContexts']=前置上下文(上下文消息,下游上下文)
            return 合并下游
        上下文.监听('tools/post-execute',工具后监听)

        def 轮次将停监听(派发对象:object,载荷:dict):
            '阻断型 Stop 钩子在停止边界转向，让状态机看到待处理输入再跑一步。载荷是 dict'
            智能体=载荷['agent']
            停止载荷体=载荷工具.轮次共用载荷(上下文,智能体,'Stop',模型)
            停止载荷体['stop_hook_active']=False#循环守卫标志恒为假
            停止载荷体['last_assistant_message']=None#恒为 null
            合并=执行钩子点('Stop','',停止载荷体,{
                'agent':智能体,
                'turn':载荷['turn'] if 'turn' in 载荷 else None,
            })
            if 合并.判定=='deny':
                文本=合并.原因 if 合并.原因 is not None and 合并.原因!='' else 'continue: 已被 Stop 钩子阻断'#空串原因回落默认（原 ||）
                智能体.转向(消息工具.创建用户消息({'content':[{'type':'text','text':文本}],'source':插件来源}))
        上下文.监听('agent/turn-stopping',轮次将停监听)

default=钩子codex插件
