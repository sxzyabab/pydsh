'''Claude Code 钩子桥。钩子点是 SessionStart、UserPromptSubmit、PreToolUse、PostToolUse、Stop、SubagentStart、SubagentStop。
标准错误摘要上限是写入 hook/result 的 stderr 截断字节数。可跑配置是解析后会执行的命令钩子。
'''
from __future__ import annotations
import json,os,time,threading
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.schemastery import 数字字段,字符串字段
from ...模型后端.llm import 消息工具
from ..钩子协议 import (
    追加钩子调用,
    追加钩子结果,
    创建分离运行,
    默认钩子超时毫秒,
    默认标准错误摘要最大字节,
    判断匹配命中,
    合并钩子输出,
    执行钩子,
    运行选项,
    钩子调用,
    钩子结果记录,
)
from . import (
    配置,
    异常,
)
from .配置 import 解析克劳德代码配置
if 仅类型检查:
    from ...依赖.cordis import 上下文

配置={
    'configPath':字符串字段(),#hooks.json 路径，或 hooks 键里放配置的设置文件；必填
    'pluginRoot':字符串字段(),#替换命令字符串里的 ${CLAUDE_PLUGIN_ROOT}
    'projectDir':字符串字段(),#替换 ${CLAUDE_PROJECT_DIR} 并导出为钩子环境变量
    'defaultTimeoutMs':数字字段(默认值=默认钩子超时毫秒),
    'stderrSummaryMaxChars':数字字段(默认值=默认标准错误摘要最大字节),
}
插件来源={'kind':'hooks-claude-code'}
子智能体类型='general-purpose'#桥在 SubagentStart/Stop 上报的 agent_type；harness 无按种类标签
处理器计数=0

from .异常 import 钩子claude错误

def 获取单调纳秒()->int:
    '单调时钟纳秒，供钩子时长计量'
    return time.perf_counter_ns()

def 下一条处理器标识(钩子点:str)->str:
    '每个处理器的稳定 id，用来在日志里把调用/结果对上'
    global 处理器计数
    处理器计数+=1
    return 'claude-code:'+钩子点+':'+str(处理器计数)

def 断言正整数(名字:str,数值:object):
    '摘要上限约束的是持久事件字段——必须是正整数，否则切片会静默失常'
    if isinstance(数值,bool) or (not isinstance(数值,int)) or 数值<1:
        raise TypeError('hooks-claude-code: '+名字+' 必须是正整数')

def 最后轮次(上下文:上下文,智能体:object)->int:
    '智能体日志里最后一个打开轮次号；没有智能体则为 0'
    if 智能体 is None:
        return 0
    边界=上下文.sessionProjections.状态(智能体.session,'turnBoundary')
    return 边界['lastTurn']

def 拼接块文本(内容:object)->str:
    '把内容块摊成钩子载荷携带的文本（常见情况）。内容是块 dict 列表'
    文本片段=[]
    内容块列表=内容 if 内容 is not None else []
    for 内容块 in 内容块列表:
        if 内容块['type']=='text':
            文本片段.append(内容块['text'] if 'text' in 内容块 and 内容块['text'] is not None else '')
    return ''.join(文本片段)

def 共用载荷(上下文:上下文,智能体:object,事件:str)->dict:
    '每份 CC 载荷上的公共字段。智能体是对象或 None'
    if 智能体 is None:
        文本记录路径=''
        会话号=''
        工作目录=os.getcwd()
    else:
        会话头=智能体.session.header
        会话号=会话头['id'] if 'id' in 会话头 and 会话头['id'] is not None else ''
        if 'cwd' in 会话头 and 会话头['cwd'] is not None and 会话头['cwd']!='':#空串 cwd 视为无，回落进程 cwd（原 ||）
            工作目录=会话头['cwd']
        else:
            工作目录=os.getcwd()
        文本记录路径=''#持久化缝不暴露制品路径
    return {
        'session_id':会话号,
        'transcript_path':文本记录路径,
        'cwd':工作目录,
        'hook_event_name':事件,
    }

def 会话开始载荷(上下文:上下文,智能体:object,来源:object)->dict:
    'SessionStart 方言载荷'
    载荷=共用载荷(上下文,智能体,'SessionStart')
    载荷['source']=来源
    return 载荷

def 提示载荷(上下文:上下文,智能体:object,内容:object)->dict:
    'UserPromptSubmit 方言载荷'
    载荷=共用载荷(上下文,智能体,'UserPromptSubmit')
    载荷['prompt']=拼接块文本(内容)
    return 载荷

def 工具前载荷(上下文:上下文,执行:object)->dict:
    'PreToolUse 方言载荷。执行是 dict'
    智能体=执行.智能体
    载荷=共用载荷(上下文,智能体,'PreToolUse')
    载荷['tool_name']=执行.工具名
    载荷['tool_input']=执行.参数
    载荷['tool_use_id']=执行.调用号
    return 载荷

def 工具后载荷(上下文:上下文,执行:object,结果:dict)->dict:
    'PostToolUse 方言载荷。执行与结果都是 dict'
    智能体=执行.智能体
    载荷=共用载荷(上下文,智能体,'PostToolUse')
    载荷['tool_name']=执行.工具名
    载荷['tool_input']=执行.参数
    载荷['tool_use_id']=执行.调用号
    载荷['tool_response']=拼接块文本(结果['content'] if 'content' in 结果 else None)
    return 载荷

def 停止载荷(上下文:上下文,智能体:object)->dict:
    'Stop 方言载荷；循环守卫标志恒为假'
    载荷=共用载荷(上下文,智能体,'Stop')
    载荷['stop_hook_active']=False
    return 载荷

def 子智能体载荷(上下文:上下文,事件:str,信息:object,孩子:object)->dict:
    '从 CC 公共字段（孩子智能体在场时用其 session_id/cwd）加上子智能体钩子字段，组装 SubagentStart/SubagentStop 载荷。信息是 dict'
    载荷=共用载荷(上下文,孩子,事件)
    载荷['agent_id']=信息.标识
    载荷['agent_type']=子智能体类型
    if 事件=='SubagentStop':
        载荷['stop_hook_active']=False#恒为假
    return 载荷

__all__=['钩子claude插件','配置','钩子claude错误']

class 钩子claude插件:
    '读或解析失败只记日志，不登记任何钩子'
    依赖=['shell','sessionProjections']#执行钩子必须有 bash；轮次号来自会话投影
    可选依赖=['agents']#按会话取在线智能体；拿不到就不带智能体信息
    Config=配置

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        #摘要上限和默认超时先落定，上限不是正整数就抛掉。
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

        #读配置并替换占位符；失败只记日志并返回，不装监听。
        try:
            with open(配置路径,'r',encoding='utf-8') as 文件:
                原始=json.loads(文件.read())
            替换变量={}
            if 'pluginRoot' in 配置值 and 配置值['pluginRoot'] is not None:
                替换变量['pluginRoot']=配置值['pluginRoot']
            if 'projectDir' in 配置值 and 配置值['projectDir'] is not None:
                替换变量['projectDir']=配置值['projectDir']
            解析结果=解析克劳德代码配置(原始,替换变量)
            for 跳过 in 解析结果.跳过:
                上下文.日志.警告('hooks-claude-code: skipping unsupported "'+跳过.类型+'" hook on '+跳过.事件+' (only command hooks run)')
        except (OSError,json.JSONDecodeError,UnicodeDecodeError,SyntaxError,TypeError,ValueError) as 错误:
            上下文.日志.警告('hooks-claude-code: could not load hook config "'+str(配置路径)+'": '+str(错误)+' — no hooks registered')
            return

        #留下可跑组，拆除时排空还在跑的分离钩子。
        可跑配置=解析结果.配置
        分离=创建分离运行()
        子智能体孩子表={}#子智能体运行到孩子智能体；开始边留下直到成对结束边
        def 取得排空()->可调用:
            '登记拆除时排空分离钩子运行'
            return 分离.排空在飞运行
        上下文.副作用(取得排空,'hooks-claude-code: drain detached hook runs')

        def 执行钩子点(钩子点:str,匹配主体:object,载荷:dict,选项:dict)->object:
            '跑 point 上配置的、匹配器选中 matchQuery 的每条命令钩子，stdin 带该事件的 payload，再折合结果。选项是 dict'
            #先取会话工作目录；项目目录有显式配置就用它，否则用会话目录。
            组列表=可跑配置[钩子点] if 钩子点 in 可跑配置 else ()
            输出列表=[]
            智能体=选项['agent'] if 'agent' in 选项 else None
            轮次=选项['turn'] if 'turn' in 选项 else None
            工作目录=None
            if 智能体 is not None:
                会话头=智能体.session.header
                if 'cwd' in 会话头:
                    工作目录=会话头['cwd']
            if 'projectDir' in 配置值 and 配置值['projectDir'] is not None:
                项目目录=配置值['projectDir']
            else:
                项目目录=工作目录
            钩子环境={'CLAUDE_PROJECT_DIR':项目目录} if 项目目录 is not None else None

            #命中之后先记本轮调用，再执行这条命令。
            for 组 in 组列表:
                匹配器=组.匹配器
                if not 判断匹配命中(匹配器,匹配主体,'claude-code'):
                    continue
                for 钩子 in 组.钩子:
                    处理器标识=下一条处理器标识(钩子点)
                    会话=智能体.session if 智能体 is not None else None
                    if 会话 is not None and 轮次 is not None:
                        追加钩子调用(会话,钩子调用(轮次,钩子点,'claude-code',处理器标识,匹配器))
                    本次选项=运行选项(载荷,默认超时,True,钩子点,工作目录,钩子环境)#Claude Code 的 stdin 末尾要换行
                    运行结果=执行钩子(上下文.shell,钩子,本次选项,获取单调纳秒)
                    输出=运行结果.输出
                    时长=运行结果.时长毫秒
                    输出列表.append(输出)

                    #改写和系统消息还不会兑现，只记警告；轮次内再写结果事件。
                    if 输出.更新输入 is not None:
                        上下文.日志.警告('hooks-claude-code: '+钩子点+' hook requested updatedInput, which is not yet honored (ignored)')
                    if 输出.系统消息 is not None:
                        上下文.日志.警告('hooks-claude-code: '+钩子点+' hook emitted a systemMessage, which is not yet surfaced (ignored)')
                    if 会话 is not None and 轮次 is not None:
                        追加钩子结果(会话,钩子结果记录(轮次,钩子点,处理器标识,输出,标准错误摘要上限,时长))
            return 合并钩子输出(输出列表)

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
                    合并=执行钩子点('SessionStart',来源,会话开始载荷(上下文,智能体,来源),{'agent':智能体})
                    上下文消息=从合并获取上下文(合并)
                    if 上下文消息 is not None:
                        智能体.注入(上下文消息)
                except Exception as 错误:
                    上下文.日志.警告('hooks-claude-code: SessionStart hook failed: '+str(错误))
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
            'UserPromptSubmit → PreStepDecision。提示文本是载荷；没有匹配主体。载荷是 dict'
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
            合并=执行钩子点('UserPromptSubmit','',提示载荷(上下文,智能体,内容),{
                'agent':智能体,
                'turn':载荷['turn'] if 'turn' in 载荷 else None,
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
            'PreToolUse → PreToolDecision。匹配主体是工具名。执行是 dict'
            智能体=执行.智能体
            轮次=最后轮次(上下文,智能体)
            选项={'turn':轮次}
            if 智能体 is not None:
                选项['agent']=智能体
            合并=执行钩子点('PreToolUse',执行.工具名,工具前载荷(上下文,执行),选项)
            if 合并.判定=='deny':
                原因=合并.原因 if 合并.原因 is not None and 合并.原因!='' else '已被 PreToolUse 钩子阻断'#空串原因回落默认（原 ||）
                return {'kind':'deny','reason':原因}
            if 合并.判定=='ask':
                判定={'kind':'ask'}
                if 合并.原因 is not None:
                    判定['reason']=合并.原因
                return 判定
            return 下一步()
        上下文.监听('tools/pre-execute',工具前监听)

        def 工具后监听(派发对象:object,执行:object,结果:dict,下一步:可调用)->dict:
            'PostToolUse → PostToolDecision。匹配主体是工具名。执行与结果都是 dict'
            智能体=执行.智能体
            轮次=最后轮次(上下文,智能体)
            选项={'turn':轮次}
            if 智能体 is not None:
                选项['agent']=智能体
            合并=执行钩子点('PostToolUse',执行.工具名,工具后载荷(上下文,执行,结果),选项)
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
            合并=执行钩子点('Stop','',停止载荷(上下文,智能体),{
                'agent':智能体,
                'turn':载荷['turn'] if 'turn' in 载荷 else None,
            })
            if 合并.判定=='deny':
                文本=合并.原因 if 合并.原因 is not None and 合并.原因!='' else 'continue: 已被 Stop 钩子阻断'#空串原因回落默认（原 ||）
                智能体.转向(消息工具.创建用户消息({'content':[{'type':'text','text':文本}],'source':插件来源}))
        上下文.监听('agent/turn-stopping',轮次将停监听)

        def 子智能体开始监听(信息:object,*位置参数:object):
            'SubagentStart 可以注入孩子上下文；用活着的孩子工作区，以及通用的智能体类型匹配主体。信息是 dict'
            智能体表=上下文.获取服务('agents',False)
            孩子=智能体表.获取(信息.标识) if 智能体表 is not None else None
            if 孩子 is not None:
                子智能体孩子表[信息.运行标识]=孩子
            def 任务():
                '分离链：跑 SubagentStart 并注入孩子'
                try:
                    选项={}
                    if 孩子 is not None:
                        选项['agent']=孩子
                    合并=执行钩子点('SubagentStart',子智能体类型,子智能体载荷(上下文,'SubagentStart',信息,孩子),选项)
                    上下文消息=从合并获取上下文(合并)
                    if 上下文消息 is not None and 孩子 is not None:
                        孩子.注入(上下文消息)
                except Exception as 错误:
                    #分离链里注入可抛智能体包多种错误，契约未钉死
                    上下文.日志.警告('hooks-claude-code: SubagentStart hook failed: '+str(错误))
            完成=threading.Event()#分离链落地
            def 执行分离链():
                '后台执行分离链'
                try:#钩子失败已在任务里记下
                    任务()
                finally:#成败都算落地
                    分离.标记落地(完成)
            分离.登记在飞运行(完成)#纳入拆除排空
            threading.Thread(target=执行分离链, daemon=True).start()
        上下文.监听('subagent/start',子智能体开始监听)

        def 子智能体结束监听(信息:object,*位置参数:object):
            'SubagentStop 只观察。信息是 dict'
            运行标识=信息.运行标识
            孩子=子智能体孩子表[运行标识] if 运行标识 in 子智能体孩子表 else None
            if 孩子 is None:
                智能体表=上下文.获取服务('agents',False)
                孩子=智能体表.获取(信息.标识) if 智能体表 is not None else None
            if 运行标识 in 子智能体孩子表:
                del 子智能体孩子表[运行标识]
            def 任务():
                '分离链，只观察'
                选项={}
                if 孩子 is not None:
                    选项['agent']=孩子
                执行钩子点('SubagentStop',子智能体类型,子智能体载荷(上下文,'SubagentStop',信息,孩子),选项)
            完成=threading.Event()#分离链落地
            def 执行分离链():
                '后台执行分离链'
                try:#观察钩子可抛
                    任务()
                finally:#成败都算落地
                    分离.标记落地(完成)
            分离.登记在飞运行(完成)#纳入拆除排空
            threading.Thread(target=执行分离链, daemon=True).start()
        上下文.监听('subagent/end',子智能体结束监听)

default=钩子claude插件
