'''派生：子体创建所需的选项、深度、初始与结算消息、进程外辅助'''
from __future__ import annotations
from dataclasses import dataclass as 数据类
from typing import TYPE_CHECKING as 仅类型检查
from ....内核.系统提示词 import 人设段落名,人设顺序#遮蔽部署人设须同名同序
from .深度 import 委托深度工具
from ..异常 import 子智能体深度错误
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....内核.会话 import 会话

子智能体委托上下文=(
    '你是被委托的子智能体：权限范围在启动时已经固定，不能从本次会话内部'
    +'放宽——需要审批的操作会被自动拒绝。'
    +'当任务需要超出该范围的访问时，不要重试被拒绝的操作；在回复里说明'
    +'这一限制，以便委托方智能体处理。'
)

@数据类(frozen=True)
class 委托策略覆盖:
    '在委托边界播种到子会话日志的策略'
    沙盒模式:object#父会话的显式沙盒模式覆盖；没有则为 None
    审批策略:str|None=None#组合了审批能力时为 never，否则缺席

@数据类
class 子体组合:
    '创建窗口里要套上的人设和工具过滤。没给的是 None'
    人设:object=None
    工具过滤:object=None

class 子体派生工具:
    '围绕一次委托解析子体的深度、选项、元数据与创建窗口组合'
    @staticmethod
    def 解析子深度(父智能体:object,最大深度:int|None=None)->int:
        '从父解析子体委托深度并强制可选上限。持久父头是单调下限，因此恢复的父不能像顶层一样委托'
        子深度=委托深度工具.委托深度于(父智能体)+1
        if 最大深度 is not None and 子深度>最大深度:
            raise 子智能体深度错误(子深度,最大深度)
        return 子深度

    @staticmethod
    def 父委托智能体选项(父智能体:object)->dict:
        '委托用的父路由：请求头拥有提供方、模型与推理力度，其余仍用父选项'
        父选项=dict(父智能体.options)
        请求头=父智能体.session.请求头()
        配置=None if 请求头 is None or 'config' not in 请求头 else 请求头['config']
        if not isinstance(配置,dict):
            return 父选项
        结果={字段名:字段值 for 字段名,字段值 in 父选项.items() if 字段名 not in ('provider','model','reasoningEffort')}
        结果['provider']=配置['provider']
        结果['model']=配置['model']
        if 'reasoningEffort' in 配置 and 配置['reasoningEffort'] is not None:
            结果['reasoningEffort']=配置['reasoningEffort']
        return 结果

    @staticmethod
    def 解析子智能体选项(父智能体:object,请求:dict|None,子深度:int)->dict:
        '解析子体的 AgentOptions：除非请求覆盖，否则继承父的提供方/模型/推理力度/maxTokens，并盖上子体自己的委托深度。换了路由又没点力度时清掉父的力度'
        父选项=子体派生工具.父委托智能体选项(父智能体)
        结果={}
        for 字段名 in ('provider','model','reasoningEffort','maxTokens'):
            if 字段名 in 父选项 and 父选项[字段名] is not None:
                结果[字段名]=父选项[字段名]
        if 请求 is not None:
            结果.update(请求)
        结果['subagentDepth']=子深度
        路由变了=结果.get('provider')!=父选项.get('provider') or 结果.get('model')!=父选项.get('model')
        请求点了力度=请求 is not None and 'reasoningEffort' in 请求 and 请求['reasoningEffort'] is not None
        if 路由变了 and not 请求点了力度 and 'reasoningEffort' in 结果:
            del 结果['reasoningEffort']
        return 结果

    @staticmethod
    def 子会话元数据(父智能体:object,子深度:int,已播种:bool)->dict:
        '建造子会话的耐久创建元数据：父的工作区、其直接谱系、粗产品来源、必须活过持久化的递归预算、是否继承父日志前缀（含显式空前缀），以及子体运行所在的组合'
        父头=父智能体.session.header
        预设服务=None
        父上下文=父智能体.ctx
        if 父上下文 is not None:
            预设服务=父上下文.获取服务('agentPresets')
        智能体预设=None
        if 预设服务 is not None:
            智能体预设=预设服务.已组合预设(父上下文)
        结果={'parentSession':父头['id'] if 'id' in 父头 else None,'origin':'subagent','delegationDepth':子深度,'isSeeded':bool(已播种)}
        工作区=父头['cwd'] if 'cwd' in 父头 else None
        if 工作区 is not None:
            结果['cwd']=工作区
        if 智能体预设 is not None:
            结果['agentPreset']=智能体预设
        return 结果

    @staticmethod
    def 应用子体组合(子上下文:上下文,父智能体:object,组合:子体组合):
        '在创建窗口内组合一个子体：加入其父的预设，登记固定的委托作用域声明，然后应用子体自己的遮蔽人设段落与工具限制'
        预设服务=子上下文.获取服务('agentPresets')
        if 预设服务 is not None:
            预设服务.从父组合(子上下文,父智能体.ctx)
        子上下文.systemPrompt.上下文({'name':'subagent:delegation','order':120,'text':子智能体委托上下文})
        人设=组合.人设
        if 人设 is not None:
            子上下文.systemPrompt.段落({'name':人设段落名,'order':人设顺序,'text':人设})
        工具过滤=组合.工具过滤
        if 工具过滤 is not None:
            子上下文.tools.restrict(工具过滤)

    @staticmethod
    def 捕获委托策略覆盖(父智能体:object)->委托策略覆盖:
        '捕获要播种进一次委托的策略。在子体 start 的第一次等待之前同步调用：后来的父切换属于父的未来，不属于本子体'
        父上下文=父智能体.ctx
        沙盒模式=None
        审批策略=None
        if 父上下文 is not None:
            沙盒政策=父上下文.获取服务('sandboxPolicy')
            if 沙盒政策 is not None:
                沙盒模式=沙盒政策.覆盖于(父智能体.session)
            if 父上下文.获取服务('approval') is not None:
                审批策略='never'
        return 委托策略覆盖(沙盒模式,审批策略)

    @staticmethod
    def 追加委托策略覆盖(子会话:会话,覆盖:委托策略覆盖):
        "把捕获的委托策略作为 source: 'delegation' 事件追加到子体自己的日志，位于未发布创建窗口内"
        if 覆盖.沙盒模式 is not None:
            子会话.追加('sandbox/mode',{'mode':覆盖.沙盒模式,'source':'delegation'})
        if 覆盖.审批策略 is not None:
            子会话.追加('approval/policy',{'policy':覆盖.审批策略,'source':'delegation'})
