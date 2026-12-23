from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.schemastery import 字符串字段,布尔字段,整数字段,列表字段,复合类型字段,常量字段,字典字段,自然数字段
from ...内核.工具 import 工具定义工具
from ...模型后端.llm import harness错误
from ..子智能体 import 委托深度工具,子智能体启动请求,子智能体激活规格
from ..子智能体 import (
    子智能体错误,子智能体无权,子智能体不可恢复,子智能体不支持图片,
    子智能体正在排空,子智能体激活关闭中,子智能体数量已满,子智能体续跑不可用,
    子智能体持久化不可用,子智能体父体不可用,子智能体输入已关闭,子智能体已存在,
    子智能体配置非法,子智能体能力不足,子智能体提供方重复,子智能体无提供方,
    子智能体不可续跑,子智能体超时非法,子智能体目录非法,子智能体没有目录,
    子智能体查询不可用,子智能体投影不可用,子智能体会话存储不可用,
    子智能体工作目录不可用,子智能体拆除失败,子智能体名称非法,子智能体名称重复,
    子智能体未实现,子智能体工具过滤空,子智能体模型选择不可用,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行

委托工具集合=[]#可见委托工具定义，指引只列当前作用域看得到的
配置={#部署配置：委托到哪个提供方以及子体默认值
    'provider':字符串字段(可空=False),
    'toolName':字符串字段(默认值='subagent'),
    'modelSelectionSettings':布尔字段(默认值=False),
    'agentOptions':字典字段(字典结构={
        'provider':字符串字段(),
        'model':字符串字段(),
        'reasoningEffort':字符串字段(),
        'maxTokens':整数字段(默认值=1),
    },默认值=None),#省略时保持未定义
    'persona':字符串字段(),
    'toolFilter':字典字段(字典结构={
        'allow':列表字段(字符串字段(),默认值=None),#省略allow时不物化空数组
        'deny':列表字段(字符串字段(),默认值=None),#省略deny时不物化空数组
    },默认值=None),#省略整个过滤
    'maxDepth':复合类型字段(自然数字段(),常量字段('provider-managed')),#无默认；省略读 Host 设置
}

__all__=['子智能体工具插件','配置','工具子智能体错误','作为工具失败']

#一个领域类型一个已经落过盘的码。不登记父类，避免子类被父类的码盖住
_失败码表=(
    (子智能体无权,'UNAUTHORIZED'),
    (子智能体不可恢复,'NOT_RESUMABLE'),
    (子智能体不支持图片,'MODEL_DOES_NOT_SUPPORT_IMAGES'),
    (子智能体正在排空,'DRAINING'),
    (子智能体激活关闭中,'ACTIVATION_CLOSING'),
    (子智能体数量已满,'ACTIVATION_LIMIT_REACHED'),
    (子智能体续跑不可用,'CONTINUATION_UNAVAILABLE'),
    (子智能体持久化不可用,'PERSISTENCE_UNAVAILABLE'),
    (子智能体父体不可用,'PARENT_UNAVAILABLE'),
    (子智能体输入已关闭,'INPUT_CLOSED'),
    (子智能体已存在,'DUPLICATE_CHILD'),
    (子智能体配置非法,'INVALID_CONFIG'),
    (子智能体能力不足,'UNSUPPORTED_CAPABILITY'),
    (子智能体提供方重复,'DUPLICATE_PROVIDER'),
    (子智能体无提供方,'NO_PROVIDER'),
    (子智能体不可续跑,'NOT_CONTINUABLE'),
    (子智能体超时非法,'INVALID_TIMEOUT'),
    (子智能体目录非法,'INVALID_CWD'),
    (子智能体没有目录,'NO_CWD'),
    (子智能体查询不可用,'SUBAGENT_CONTROL_QUERY_UNAVAILABLE'),
    (子智能体投影不可用,'SUBAGENT_CONTROL_PROJECTIONS_UNAVAILABLE'),
    (子智能体会话存储不可用,'SUBAGENT_CONTROL_SESSION_STORE_UNAVAILABLE'),
    (子智能体工作目录不可用,'WORKING_DIRECTORY_UNAVAILABLE'),
    (子智能体拆除失败,'ACTIVATION_TEARDOWN_FAILED'),
    (子智能体名称非法,'INVALID_AGENT_NAME'),
    (子智能体名称重复,'DUPLICATE_AGENT_NAME'),
    (子智能体未实现,'NOT_IMPLEMENTED'),
    (子智能体工具过滤空,'EMPTY_TOOL_FILTER'),
    (子智能体模型选择不可用,'MODEL_SELECTION_UNAVAILABLE'),
)


class 工具子智能体错误(harness错误):
    '子智能体失败在工具边界的投影。name 保持 SubagentError，与已经落盘的工具结果一致'
    def __init__(自身,消息:str,码:str):
        '码来自领域类型映射，或本层判定调用方智能体缺失'
        super().__init__(消息,码)
        自身.name='SubagentError'


def 取子智能体失败码(错误:object)->str|None:
    '把子智能体失败映射成工具结果里的稳定码。没登记的类型返回 None'
    for 类型,码 in _失败码表:
        if isinstance(错误,类型):
            return 码
    return None


def 作为工具失败(错误:object):
    '领域失败换成带 name/code 的工具错误。没登记的类型原样再抛'
    码=取子智能体失败码(错误)
    if 码 is None:
        raise 错误
    raise 工具子智能体错误(str(错误),码) from 错误

def 提供方措辞(继承会话:bool)->dict:
    '由提供方的会话历史描述符得到面向模型的措辞'
    if 继承会话:
        return {
            'description':(
                '把任务委托给继承本对话的子智能体：子智能体带有到目前为止全部已完成回合（它看不到当前正在进行的回合）。当子任务'
                +'建立在本对话上下文之上时使用——后续分析、'
                +'复查、延续——同时不让这项工作本身消耗本对话的上下文。'
                +'你收到的是它的结果，而不是中间步骤。'
            ),
            'promptDescription':(
                '交给子智能体的任务。它已经看过本对话已完成的回合，所以可以在此基础上继续，'
                +'只说明新增内容。'
            ),
        }
    return {
        'description':(
            '把一项自包含任务委托给子智能体（在自己的上下文里工作的独立智能体），'
            +'以便卸下聚焦、独立的工作——调研、范围明确的'
            +'实现、分析——从而不消耗本对话的上下文。子智能体'
            +'返回结果，而不是中间步骤。'
        ),
        'promptDescription':(
            '交给子智能体的完整、自包含任务。它不共享本'
            +'对话的上下文，所以要写上它需要的一切。'
        ),
    }

class 子智能体工具插件:
    '安装委托工具。每次委托都启动一次受管理激活并立刻返回子 id'
    依赖=['tools','subagents','systemPrompt','sessionProjections']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        if 配置值.get('modelSelectionSettings') is True:
            raise 子智能体模型选择不可用(
                'tool-subagent: `modelSelectionSettings` 需要在 Host 作用域挂上 '
                +'@deepseek-ai/dsh-tool-subagent/model-selection-settings',
            )#本树没有该宿主模块，大声失败
        _安装委托(上下文,配置值)

def _安装委托(上下文:上下文,配置值:dict):
    '登记面向模型的委托工具与多工具指引'
    #深度和过滤先核对，工具名缺省为 subagent
    最大深度=配置值['maxDepth'] if 'maxDepth' in 配置值 else None
    if 最大深度!='provider-managed':
        委托深度工具.断言子智能体最大深度(最大深度)
    工具过滤=配置值['toolFilter'] if 'toolFilter' in 配置值 else None
    if 工具过滤 is not None and ('allow' not in 工具过滤 or 工具过滤['allow'] is None) and ('deny' not in 工具过滤 or 工具过滤['deny'] is None):
        raise 子智能体工具过滤空('tool-subagent: 配置了 `toolFilter`，但既没有 `allow` 也没有 `deny`——去掉该键或填上过滤')
    工具名=配置值['toolName'] if 'toolName' in 配置值 and 配置值['toolName'] is not None else 'subagent'
    提供方名=配置值['provider']
    拆除工具=None
    def 挂载(提供方:object):
        '提供方出现时登记面向模型的委托工具。提供方为对象'
        nonlocal 拆除工具
        #深度和选项必须是这份提供方广告过的能力
        能力=提供方.能力
        解析深度=上下文.subagents.解析最大深度(配置值['maxDepth'] if 'maxDepth' in 配置值 else None)
        if 解析深度 is not None and 能力.深度上限 is not True:
            raise 子智能体能力不足(
                'tool-subagent: 提供方 "'+提供方.名称+'" 无法强制 maxDepth（没有 depthLimit 能力）——'
                +"把 maxDepth 设为 'provider-managed'，把递归预算留给提供方",
            )
        if 'agentOptions' in 配置值 and 配置值['agentOptions'] is not None and 能力.智能体选项 is not True:
            raise 子智能体能力不足(
                'tool-subagent: 提供方 "'+提供方.名称+'" 不支持子级 agentOptions',
            )
        #继承父对话与能否续跑，决定模型看到的说明
        措辞=提供方措辞(bool(提供方.继承父上下文))
        可续运行=callable(getattr(提供方,'准备可续运行',None))#本地后端才能收后续
        if 可续运行:
            描述后缀=' 此工具启动一个独立管理的子智能体并立即返回其 id。运行时会在它结束时通知你。子智能体用 `send_message` 报告结果；在它运行时用 `send_message` 引导它，或在它结束后继续对话。'
        else:
            描述后缀=' 此工具启动一个独立管理的子智能体并立即返回其 id。运行时会在它结束时通知你。完成通知包含它的最终回答。此后端不接受后续消息。'
        参数表={
            'cwd':{
                'type':'string',
                'description':'子智能体的初始工作目录。相对路径相对于你的当前目录；省略则继承它。之后任一方的目录变更互不影响。',
            },
            'description':{
                'type':'string',
                'required':True,
                'description':'委托任务的简短说明（3 到 5 个词），用于展示。',
            },
            'prompt':{
                'type':'string',
                'required':True,
                'description':措辞['promptDescription'],
            },
        }
        def 渲染(_参数:object,结果值:dict)->list:
            '渲染已启动的子 id'
            return [{'type':'text','text':'已启动子智能体 '+str(结果值['subagentId'])}]
        def 可并行()->bool:
            '子体从不改父会话'
            return True
        def 执行(参数:dict,执行元数据:工具执行)->dict:
            '启动一次受管理激活并返回子 id'
            if 执行元数据.智能体 is None:
                raise 工具子智能体错误('子智能体工具需要调用方智能体（exec.agent 未定义）','NO_AGENT')
            父智能体=执行元数据.智能体
            解析深度=上下文.subagents.解析最大深度(配置值['maxDepth'] if 'maxDepth' in 配置值 else None)
            请求=子智能体启动请求(
                ({'type':'text','text':参数['prompt']},),
                父智能体,
                参数['cwd'] if 'cwd' in 参数 and 参数['cwd'] is not None else None,
                None,None,
                配置值['agentOptions'] if 'agentOptions' in 配置值 and 配置值['agentOptions'] is not None else None,
                None,
                解析深度,
                工具过滤,
                配置值['persona'] if 'persona' in 配置值 and 配置值['persona'] is not None else None,
            )
            规格=子智能体激活规格(提供方名,参数['description'],请求,'parent')
            try:
                激活=上下文.subagents.启动激活(规格)#子体已启动
            except 子智能体错误 as 错误:
                作为工具失败(错误)
            return {'kind':'activation','subagentId':激活.子标识}
        #登记进工具缝；拆除时从可见集合拿走
        定义=工具定义工具.定义工具({
            'name':工具名,
            'description':措辞['description']+描述后缀,
            'parameters':参数表,
            'output':{
                'schema':{
                    'type':'object',
                    'additionalProperties':False,
                    'properties':{
                        'kind':{'type':'string','required':True,'const':'activation'},
                        'subagentId':{'type':'string','required':True},
                    },
                },
                'render':渲染,
            },
            'isConcurrencySafe':可并行,
            'execute':执行,
        })
        登记拆除=上下文.tools.登记(定义)
        委托工具集合.append(定义)
        def 拆除本工具():
            '卸工具并移出可见集合'
            if 定义 in 委托工具集合:
                委托工具集合.remove(定义)
            登记拆除()
        拆除工具=拆除本工具
    def 提供方出现(提供方:object):
        '本提供方且尚未挂载则挂载。提供方为对象'
        if 提供方.名称==提供方名 and 拆除工具 is None:
            挂载(提供方)
    def 提供方消失(名:str):
        '不是本提供方或未挂载则忽略'
        nonlocal 拆除工具#卸掉后清空
        if 名!=提供方名 or 拆除工具 is None:
            return
        拆除工具()
        拆除工具=None
    #同名提供方进出时挂上或卸掉；已在册就立刻挂
    上下文.监听('subagent/provider-added',提供方出现)
    上下文.监听('subagent/provider-removed',提供方消失)
    现存=上下文.subagents.取提供方(提供方名)
    if 现存 is not None:
        挂载(现存)
    else:
        上下文.日志.信息('子智能体提供方 "'+提供方名+'" 尚未注册；"'+工具名+'" 工具会在它出现时登记')
    def 段落文本(上下文元:dict)->str:
        '只有本工具是当前作用域里排序后的第一个可见委托工具时才写指引'
        if 拆除工具 is None:
            return ''
        作用域=上下文元['scope'] if 'scope' in 上下文元 else None
        可见=[]
        for 工具 in 委托工具集合:
            if 上下文.tools.获取(工具.名称,作用域) is 工具:
                可见.append(工具.名称)
        可见.sort()
        if len(可见)==0 or 可见[0]!=工具名:
            return ''
        名字=' 或 '.join('`'+可见名+'`' for 可见名 in 可见)
        return '在同一条助手消息里用 '+名字+' 一起启动彼此独立的委托，并在它们运行时继续做有用的工作。'
    #系统提示只由排序后的第一份委托工具来写
    上下文.systemPrompt.段落({
        'name':'tool:'+工具名,
        'order':上下文.systemPrompt.获取段落顺序('TOOL_SUBAGENT'),
        'text':段落文本,
    })

default=子智能体工具插件
