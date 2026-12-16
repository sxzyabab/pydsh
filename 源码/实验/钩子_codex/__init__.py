'''Codex 钩子桥。钩子点是 PreToolUse、PostToolUse、SessionStart、UserPromptSubmit、Stop。
标准错误摘要上限是写入 hook/result 的 stderr 截断字节数。纯标准输出当上下文表示把干净的非 JSON stdout 当成附加上下文。
'''
import json,os,time,threading
from ...依赖.schemastery import 字符串字段,数字字段
from ...模型后端.llm import 创建用户消息
from ..钩子协议 import (
    追加钩子调用,
    追加钩子结果,
    创建分离运行,
    默认钩子超时毫秒,
    默认标准错误摘要最大字节,
    判断匹配命中,
    合并钩子输出,
    执行钩子,
)
from .配置 import 解析科德克斯配置

配置={
    'configPath':字符串字段(),#必填，加载时读一次
    'model':字符串字段(默认值=''),#Codex 每个事件都带 model
    'defaultTimeoutMs':数字字段(默认值=默认钩子超时毫秒),#Codex 默认 600000
    'stderrSummaryMaxChars':数字字段(默认值=默认标准错误摘要最大字节),
}
插件来源={'kind':'hooks-codex'}
处理器计数=0

from .异常 import 钩子codex错误

def 获取单调纳秒():
    '单调时钟纳秒，供钩子时长计量'
    return time.perf_counter_ns()

def 下一条处理器标识(钩子点):
    '每个处理器的稳定 id，用来在日志里把调用/结果对上'
    global 处理器计数
    处理器计数+=1
    return 'codex:'+钩子点+':'+str(处理器计数)

def 断言正整数(名字,数值):
    '摘要上限约束的是持久事件字段——必须是正整数，否则切片会静默失常'
    if isinstance(数值,bool) or (not isinstance(数值,int)) or 数值<1:
        raise TypeError('hooks-codex: '+名字+' 必须是正整数')

def 最后轮次(智能体):
    '智能体日志里最后一个打开轮次号；没有智能体则为 0。智能体是对象'
    if 智能体 is None:
        return 0
    for 事件 in reversed(list(智能体.session.events)):
        if 事件['type']=='turn/start':
            数据=事件['data']
            if 'turn' not in 数据 or 数据['turn'] is None:
                return 0
            return 数据['turn']
    return 0

def 拼接块文本(内容):
    '把内容块摊成钩子载荷携带的文本（常见情况）。内容是块 dict 列表'
    文本片段=[]
    内容块列表=内容 if 内容 is not None else []
    for 内容块 in 内容块列表:
        if 内容块['type']=='text':
            文本片段.append(内容块['text'] if 'text' in 内容块 and 内容块['text'] is not None else '')
    return ''.join(文本片段)

def 共用载荷(上下文,智能体,事件,模型):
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

def 轮次共用载荷(上下文,智能体,事件,模型):
    '公共字段加 turn_id，给轮次作用域事件（PreToolUse/PostToolUse/UserPromptSubmit/Stop）'
    载荷=共用载荷(上下文,智能体,事件,模型)
    载荷['turn_id']=str(最后轮次(智能体))
    return 载荷

def 命令参数(参数):
    '从工具调用的已解析参数 dict 里读取 command 字符串，否则 \'\''
    if isinstance(参数,dict) and 'command' in 参数 and isinstance(参数['command'],str):
        return 参数['command']
    return ''

def 工具前载荷(上下文,执行,模型):
    'PreToolUse 方言载荷；tool_name 与匹配主体一致，tool_input 保持 Codex 的 { command } 形状。执行是 dict'
    智能体=执行.智能体
    载荷=轮次共用载荷(上下文,智能体,'PreToolUse',模型)
    载荷['tool_name']=执行.工具名
    载荷['tool_input']={'command':命令参数(执行.参数)}
    载荷['tool_use_id']=执行.调用号
    return 载荷

def 工具后载荷(上下文,执行,结果,模型):
    'PostToolUse 方言载荷；再加上工具响应文本。执行与结果都是 dict'
    智能体=执行.智能体
    载荷=轮次共用载荷(上下文,智能体,'PostToolUse',模型)
    载荷['tool_name']=执行.工具名
    载荷['tool_input']={'command':命令参数(执行.参数)}
    载荷['tool_use_id']=执行.调用号
    载荷['tool_response']=拼接块文本(结果['content'] if 'content' in 结果 else None)
    return 载荷

__all__=['钩子codex插件','配置','钩子codex错误']

class 钩子codex插件:
    '读或解析失败只记日志，不登记任何钩子'
    依赖=['shell']
    可选依赖=['sessionPersistence']#定位文本记录；没有就只按头里给的信息走
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        #上限和超时在读文件前落定，上限不是正整数就抛掉。
        上下文=自身.上下文
        配置值=自身.配置值
        if 配置值 is None:
            配置值={}
        if 'stderrSummaryMaxChars' in 配置值:
            标准错误摘要上限=配置值['stderrSummaryMaxChars']
        else:
            标准错误摘要上限=默认标准错误摘要最大字节
        断言正整数('stderrSummaryMaxChars',标准错误摘要上限)
        if 'defaultTimeoutMs' in 配置值:
            默认超时=配置值['defaultTimeoutMs']
        else:
            默认超时=默认钩子超时毫秒
        配置路径=配置值['configPath'] if 'configPath' in 配置值 else None
        可跑配置={}

        #配置读或解析失败时只记一条日志并返回，监听器不会装上。
        try:
            with open(配置路径,'r',encoding='utf-8') as 文件:
                原始=json.loads(文件.read())
            解析结果=解析科德克斯配置(原始)
            可跑配置=解析结果['config']
            for 跳过 in 解析结果['skipped']:
                上下文.日志.警告('hooks-codex: skipping '+跳过['reason']+' on '+跳过['event']+' (only sync command hooks run)')
        except (OSError,json.JSONDecodeError,UnicodeDecodeError,SyntaxError,TypeError,ValueError) as 错误:
            上下文.日志.警告('hooks-codex: could not load hook config "'+str(配置路径)+'": '+str(错误)+' — no hooks registered')
            return

        #模型名盖到每份载荷上，拆除时排空还在跑的分离钩子。
        if 'model' in 配置值 and 配置值['model'] is not None:
            模型=配置值['model']
        else:
            模型=''
        分离=创建分离运行()
        def 取得排空():
            '登记拆除时排空分离钩子运行'
            return 分离.排空在飞运行
        上下文.副作用(取得排空,'hooks-codex: drain detached hook runs')

        def 执行钩子点(钩子点,匹配主体,载荷,选项):
            '跑并折合一个已配置的 Codex 钩子点。传入轮次时，在该未关闭轮次里记录钩子调用/结果对。分离生命周期点省略这对事件。选项是 dict'
            #智能体、轮次和会话工作目录先从选项里取好，后面每条命令都用。
            组列表=可跑配置[钩子点] if 钩子点 in 可跑配置 else []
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
                匹配器=组['matcher'] if 'matcher' in 组 else None
                if not 判断匹配命中(匹配器,匹配主体,'codex'):
                    continue
                for 钩子 in 组['hooks']:
                    处理器标识=下一条处理器标识(钩子点)
                    会话=智能体.session if 智能体 is not None else None
                    if 会话 is not None and 轮次 is not None:
                        调用数据={
                            'turn':轮次,
                            'point':钩子点,
                            'dialect':'codex',
                            'handlerId':处理器标识,
                        }
                        if 匹配器 is not None:
                            调用数据['matcher']=匹配器
                        追加钩子调用(会话,调用数据)
                    运行选项={
                        'payload':载荷,
                        'defaultTimeoutMs':默认超时,
                        'trailingNewline':False,#Codex 写 stdin 不加末尾换行
                        'expectedEventName':钩子点,#用当前钩子点守卫专属字段
                    }
                    if 工作目录 is not None:
                        运行选项['cwd']=工作目录
                    运行结果=执行钩子(上下文.shell,钩子,运行选项,获取单调纳秒)
                    输出=运行结果['output']
                    时长=运行结果['durationMs']

                    #干净的非 JSON 标准输出在这里补成附加上下文，系统消息只记警告。
                    标准输出=输出['stdout'] if 'stdout' in 输出 else None
                    if (纯标准输出当上下文 is True
                        and ('exitCode' in 输出 and 输出['exitCode']==0)
                        and ('additionalContext' not in 输出 or 输出['additionalContext'] is None)
                        and isinstance(标准输出,str)
                        and len(标准输出)>0
                        and not 标准输出.startswith('{')):
                        输出['additionalContext']=标准输出
                    输出列表.append(输出)
                    if 'systemMessage' in 输出 and 输出['systemMessage'] is not None:
                        上下文.日志.警告('hooks-codex: '+钩子点+' hook emitted a systemMessage, which is not yet surfaced (ignored)')
                    if 会话 is not None and 轮次 is not None:
                        追加钩子结果(会话,{
                            'turn':轮次,
                            'point':钩子点,
                            'handlerId':处理器标识,
                            'output':输出,
                            'stderrSummaryMaxChars':标准错误摘要上限,
                            'durationMs':时长,
                        })
            return 合并钩子输出(输出列表)

        def 从合并获取上下文(合并):
            '从钩子输出组装附加模型上下文；空则返回 None。合并是 dict'
            附加=合并['additionalContext'] if 'additionalContext' in 合并 else []
            if 附加 is None:
                return None
            if len(附加)==0:
                return None
            内容=[{'type':'text','text':文本} for 文本 in 附加]
            return 创建用户消息({'content':内容,'source':插件来源})

        def 前置上下文(本桥,下游列表):
            '前置一条上下文，不压平来源字段或其他下游元数据'
            后列=下游列表 if 下游列表 is not None else []
            return [本桥]+list(后列)

        def 智能体已创建监听(派发对象,载荷):
            '智能体创建时跑 SessionStart 并等完。载荷是 dict'
            智能体=载荷['agent']
            来源=载荷['source']
            def 任务():
                '跑 SessionStart 并注入'
                try:
                    会话载荷=共用载荷(上下文,智能体,'SessionStart',模型)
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

        def 预步骤监听(派发对象,载荷,下一步):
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
            提示载荷体=共用载荷(上下文,智能体,'UserPromptSubmit',模型)
            提示载荷体['turn_id']=str(载荷['turn'] if 'turn' in 载荷 else None)
            提示载荷体['prompt']=拼接块文本(内容)
            合并=执行钩子点('UserPromptSubmit','',提示载荷体,{
                'agent':智能体,
                'turn':载荷['turn'] if 'turn' in 载荷 else None,
                'plainStdoutAsContext':True,
            })

            #拒绝会挡住这一步；只有下游是 enter 时才把本桥上下文接上。
            if 'decision' in 合并 and 合并['decision']=='deny':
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

        def 工具前监听(派发对象,执行,下一步):
            'PreToolUse → PreToolDecision。Codex 只阻断（不兑现 allow/ask）。执行是 dict'
            智能体=执行.智能体
            轮次=最后轮次(智能体)
            选项={'turn':轮次}
            if 智能体 is not None:
                选项['agent']=智能体
            合并=执行钩子点('PreToolUse',执行.工具名,工具前载荷(上下文,执行,模型),选项)
            if 'decision' in 合并 and 合并['decision']=='deny':
                原因=合并['reason'] if 'reason' in 合并 and 合并['reason'] is not None and 合并['reason']!='' else '已被 PreToolUse 钩子阻断'#空串原因回落默认（原 ||）
                return {'kind':'deny','reason':原因}
            return 下一步()
        上下文.监听('tools/pre-execute',工具前监听)

        def 工具后监听(派发对象,执行,结果,下一步):
            'PostToolUse → PostToolDecision（带反馈阻断，或附上上下文）。执行与结果都是 dict'
            智能体=执行.智能体
            轮次=最后轮次(智能体)
            选项={'turn':轮次}
            if 智能体 is not None:
                选项['agent']=智能体
            合并=执行钩子点('PostToolUse',执行.工具名,工具后载荷(上下文,执行,结果,模型),选项)
            上下文消息=从合并获取上下文(合并)
            if 'decision' in 合并 and 合并['decision']=='deny':
                原因=合并['reason'] if 'reason' in 合并 and 合并['reason'] is not None and 合并['reason']!='' else '已被 PostToolUse 钩子阻断'#空串原因回落默认（原 ||）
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

        def 轮次将停监听(派发对象,载荷):
            '阻断型 Stop 钩子在停止边界转向，让状态机看到待处理输入再跑一步。载荷是 dict'
            智能体=载荷['agent']
            停止载荷体=轮次共用载荷(上下文,智能体,'Stop',模型)
            停止载荷体['stop_hook_active']=False#循环守卫标志恒为假
            停止载荷体['last_assistant_message']=None#恒为 null
            合并=执行钩子点('Stop','',停止载荷体,{
                'agent':智能体,
                'turn':载荷['turn'] if 'turn' in 载荷 else None,
            })
            if 'decision' in 合并 and 合并['decision']=='deny':
                文本=合并['reason'] if 'reason' in 合并 and 合并['reason'] is not None and 合并['reason']!='' else 'continue: 已被 Stop 钩子阻断'#空串原因回落默认（原 ||）
                智能体.转向(创建用户消息({'content':[{'type':'text','text':文本}],'source':插件来源}))
        上下文.监听('agent/turn-stopping',轮次将停监听)

default=钩子codex插件
