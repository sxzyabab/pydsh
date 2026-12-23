'面向模型的 get_goal、create_goal、update_goal。工具说明保持模型可读的英文，调用走目标服务的中文方法'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 是否整值数
from ...基础设施.通用工具 import 紧凑json编码
from ...依赖.schemastery import 整数字段
from ..目标 import 目标标识工具,目标引用,目标阻塞原因
from ...模型后端.llm import harness错误
from ...模型后端.llm import 消息工具
from ...内核.工具 import 工具定义工具
from .权限 import 目标工具执行,要求直接人类,完成权限
from .收尾 import 渲染收尾上下文
from . import 权限,收尾
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行
    from ..目标 import 目标视图,目标引用

更新动作=('edit','pause','resume','complete','blocked')
动作标题={
    'edit':'编辑目标',
    'pause':'暂停目标',
    'resume':'恢复目标',
    'complete':'完成目标',
    'blocked':'标记阻塞',
}
创建描述=(
    '当当前这条直接的人类请求是应当跨自主目标轮次继续的长期目标时，'
    '创建一条持久化在同一会话中的完成目标。你可以'
    '推断这一意图，不要求用户说出“创建目标”。不要把它用于'
    '琐碎的单轮工作。执行会拒绝非人类与子智能体的权限。'
)
读取描述=(
    '读取当前同一会话的目标，包括精确的 id 与 revision、目标陈述、阶段、已完成的'
    '续跑轮次、轮次上限、若有则包括阻塞原因，以及是否已武装下一次续跑。'
    '更新目标之前先调用它。'
)
更新描述=(
    '更新当前目标的精确修订。edit、pause 与 resume 需要直接的'
    '顶层人类请求。在当前目标的自动续跑期间，complete'
    '与 blocked 也可以。在达到配置的最少轮次之前，blocked 会被拒绝；模型仍然'
    '负责判断同一条件是否在这些轮次中持续存在，并且必须在 blocked_reason 里说明。'
)
目标值模式={
    'oneOf':[
        {'type':'object','additionalProperties':False,'properties':{'goal':{'type':'null','required':True}}},
        {
            'type':'object',
            'additionalProperties':False,
            'properties':{
                'goal':{
                    'type':'object',
                    'additionalProperties':False,
                    'required':True,
                    'properties':{
                        'id':{'type':'string','required':True},
                        'revision':{'type':'integer','required':True},
                        'objective':{'type':'string','required':True},
                        'phase':{'type':'string','required':True,'enum':['active','paused','blocked','complete']},
                        'roundsStarted':{'type':'integer','required':True},
                        'maxGoalRounds':{'type':'integer','required':True},
                        'blockedReason':{
                            'type':'object',
                            'additionalProperties':False,
                            'properties':{
                                'code':{'type':'string','required':True},
                                'message':{'type':'string','required':True},
                            },
                        },
                    },
                },
                'activation':{'type':'string','required':True,'enum':['armed','disarmed']},
            },
        },
    ],
}
配置={'blockedAfterConsecutiveRounds':整数字段(最小=1,默认值=3)}

@数据类(frozen=True)
class 阻塞配置:
    '加载时定下的连续阻塞轮次'
    阻塞轮次:int

def 策略指导(阻塞轮次:int)->str:
    '把部署选定的阻塞阈值写进系统提示。这段文字给模型看'
    return (
        '用目标工具处理当前会话中的一个长期完成目标。'
        'create_goal 可以从任何语言的直接人类请求推断目标意图；不要'
        '为常规单轮工作创建目标。调用 update_goal 之前先调用 get_goal，并复制它的'
        '精确 goal_id 与 revision。会话恢复或分叉之后，活动目标会被解除武装：当'
        '人类用任何措辞或语言要求继续或恢复时，使用 update_goal 的动作'
        'resume 重新武装它。只有目标真正达成时才标记 complete。仅当同一阻塞条件持续至少 '
        f'{阻塞轮次} '
        '个连续目标轮次后才标记 blocked，并把该具体条件写入 blocked_reason；困难、不确定，'
        '或仍有用的剩余工作不算阻塞。'
    )

def 解析配置(配置值:dict)->阻塞配置:
    '加载时解析阻塞阈值。非法配置直接失败，不留默认顶上'
    阻塞轮次=配置值['blockedAfterConsecutiveRounds'] if 'blockedAfterConsecutiveRounds' in 配置值 else 3
    if not 是否整值数(阻塞轮次) or 阻塞轮次<=0:
        raise TypeError('blockedAfterConsecutiveRounds 必须是正整数')
    return 阻塞配置(int(阻塞轮次))

def 有文本(文本值:object)->bool:
    '严格模式可能用空串填可选文本。空串与缺席都不算调用方提供了值'
    return 文本值 is not None and 文本值!=''

def 有轮次上限(上限值:object)->bool:
    '严格模式可能用 0 填可选上限。0 与缺席都不算调用方提供了上限'
    return 上限值 is not None and 上限值!=0

def 造目标引用(标识:str,修订:object)->目标引用:
    '从模型参数造比较交换引用'
    标识合法=len(标识)>0 and 标识==标识.strip()
    if not 标识合法 or not 是否整值数(修订) or 修订<=0:
        raise harness错误('goal_id 不能为空，revision 必须是正整数','GOAL_TOOL_INVALID_UPDATE')
    return 目标引用(目标标识工具.目标标识(标识),int(修订))

def 目标工具值(目标:目标视图|None)->dict:
    '模型看到的稳定结果。没有当前目标时只回 goal 为空'
    if 目标 is None:
        return {'goal':None}
    快照={
        'id':目标.标识,
        'revision':目标.修订,
        'objective':目标.陈述,
        'phase':目标.阶段.线上值,
        'roundsStarted':目标.已接纳轮次,
        'maxGoalRounds':目标.轮次上限,
    }
    if 目标.阻塞原因 is not None:
        快照['blockedReason']={'code':目标.阻塞原因.码,'message':目标.阻塞原因.说明}
    return {'goal':快照,'activation':目标.武装.线上值}

def 渲染目标值(_参数:object,结果值:object)->list:
    '把结构化结果渲染成紧凑 JSON 文本'
    return [{'type':'text','text':紧凑json编码(结果值)}]

目标输出={'schema':目标值模式,'render':渲染目标值}

def 呈现(标题:str,种类:str,原文:object|None=None)->dict:
    '三个工具共用的调用卡片。原文可选'
    视图={'card':'generic','title':标题,'kind':种类}
    if 原文 is not None:
        视图['rawInput']=原文
    return 视图

class 工具_目标插件:
    '登记三个目标工具和一段策略提示'
    依赖=['agents','goals','tools','systemPrompt','sessionProjections']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '加载时登记策略段落和三个目标工具'
        上下文=自身.上下文
        配置值=自身.配置值
        阻塞阈值=解析配置(配置值).阻塞轮次
        #策略段落使用这次解析出的阻塞阈值
        上下文.systemPrompt.段落({
            'name':'tool:goal',
            'order':上下文.systemPrompt.获取段落顺序('TOOL_GOAL'),
            'text':策略指导(阻塞阈值),
        })

        #get_goal 只读当前目标
        def 执行读取(_参数:object,执行元数据:工具执行)->dict:
            执行=目标工具执行(上下文,执行元数据)
            return 目标工具值(上下文.goals.获取(执行.智能体))

        def 呈现读取()->dict:
            return 呈现('读取当前目标','read')

        上下文.tools.登记(工具定义工具.定义工具({
            'name':'get_goal',
            'description':读取描述,
            'parameters':{},
            'output':目标输出,
            'execute':执行读取,
            'presentCall':呈现读取,
        }))

        #create_goal 创建前要求直接人类
        def 执行创建(参数:dict,执行元数据:工具执行)->dict:
            执行=目标工具执行(上下文,执行元数据)
            要求直接人类(上下文,执行)
            上限=参数['max_goal_rounds'] if 'max_goal_rounds' in 参数 else None
            return 目标工具值(上下文.goals.创建(执行.智能体,参数['objective'],上限))

        def 呈现创建(参数:dict)->dict:
            return 呈现('创建目标','other',参数['objective'] if 'objective' in 参数 else None)

        上下文.tools.登记(工具定义工具.定义工具({
            'name':'create_goal',
            'description':创建描述,
            'parameters':{
                'objective':{
                    'type':'string',
                    'required':True,
                    'description':'从直接的人类请求推断出的具体完成目标。',
                },
                'max_goal_rounds':{
                    'type':'number',
                    'description':'自动续跑轮次的可选正整数上限。',
                },
            },
            'output':目标输出,
            'execute':执行创建,
            'presentCall':呈现创建,
        }))

        #登记 update_goal 及其调用卡片
        def 执行更新(参数:dict,执行元数据:工具执行)->dict:
            '按 action 分发对当前修订的更新'
            执行=目标工具执行(上下文,执行元数据)
            引用=造目标引用(参数['goal_id'],参数['revision'])
            #先收下可选的陈述和轮次上限
            陈述=参数['objective'] if 'objective' in 参数 else None
            if not 有文本(陈述):
                陈述=None
            上限=参数['max_goal_rounds'] if 'max_goal_rounds' in 参数 else None
            if not 有轮次上限(上限):
                上限=None
            动作=参数['action']
            阻塞原因文本=参数['blocked_reason'] if 'blocked_reason' in 参数 else None
            #edit 只改陈述或上限，必须是直接人类
            if 动作=='edit':
                要求直接人类(上下文,执行)
                if 有文本(阻塞原因文本):
                    raise harness错误('blocked_reason 只在 action 为 blocked 时有效','GOAL_TOOL_INVALID_UPDATE')
                return 目标工具值(上下文.goals.编辑(执行.智能体,引用,陈述,上限))
            #pause 与 resume 必须是直接人类，模型不能解开暂停
            if 动作=='pause' or 动作=='resume':
                要求直接人类(上下文,执行)
                if 有文本(陈述) or 有轮次上限(上限) or 有文本(阻塞原因文本):
                    raise harness错误(
                        'objective 与 max_goal_rounds 只在 action 为 edit 时有效；blocked_reason 只在 action 为 blocked 时有效',
                        'GOAL_TOOL_INVALID_UPDATE',
                    )
                当前=上下文.goals.获取(执行.智能体)
                是这份暂停=(动作=='resume' and 当前 is not None and 当前.标识==引用.标识 and 当前.修订==引用.修订 and 当前.阶段.线上值=='paused')
                if 是这份暂停:
                    raise harness错误('模型不能恢复已暂停的目标，必须由用户恢复','GOAL_TOOL_RESUME_PAUSED')
                if 动作=='pause':
                    变更后的目标=上下文.goals.暂停(执行.智能体,引用)
                else:
                    变更后的目标=上下文.goals.恢复(执行.智能体,引用)
                return 目标工具值(变更后的目标)
            #complete 与 blocked 走完成权限，blocked 还要够连续轮次
            权限结果=完成权限(上下文,执行)
            if 有文本(陈述) or 有轮次上限(上限):
                raise harness错误('objective 与 max_goal_rounds 只在 action 为 edit 时有效','GOAL_TOOL_INVALID_UPDATE')
            if 动作=='complete' and 有文本(阻塞原因文本):
                raise harness错误('blocked_reason 只在 action 为 blocked 时有效','GOAL_TOOL_INVALID_UPDATE')
            if 动作=='blocked' and (阻塞原因文本 is None or len(阻塞原因文本.strip())==0):
                raise harness错误('action 为 blocked 时必须给 blocked_reason','GOAL_TOOL_INVALID_UPDATE')
            if 动作=='blocked' and 权限结果.种类=='goal-round' and 权限结果.目标.已接纳轮次<阻塞阈值:
                当前轮次=权限结果.目标.已接纳轮次
                raise harness错误(
                    f'blocked 至少需要连续 {阻塞阈值} 个目标轮次；当前轮次是 {当前轮次}',
                    'GOAL_TOOL_BLOCK_THRESHOLD',
                )
            if 动作=='complete':
                变更后的目标=上下文.goals.完成(执行.智能体,引用)
            else:
                变更后的目标=上下文.goals.阻塞(执行.智能体,引用,目标阻塞原因('model-reported',阻塞原因文本.strip()))
            #目标轮次触发的终态，再推迟一条收尾消息
            if 权限结果.种类=='goal-round':
                if 动作=='complete':
                    收尾内容=渲染收尾上下文(变更后的目标.陈述)
                else:
                    收尾内容=渲染收尾上下文(变更后的目标.陈述,阻塞原因文本)
                执行元数据.推迟上下文(消息工具.创建用户消息({
                    'content':收尾内容,
                    'source':{
                        'kind':'tool-goal',
                        'form':'notice',
                        'summary':消息工具.截上下文摘要(动作+': '+变更后的目标.陈述),
                    },
                }))
            return 目标工具值(变更后的目标)

        def 呈现更新(参数:dict)->dict:
            动作=参数['action'] if 'action' in 参数 else ''
            标题=动作标题[动作] if 动作 in 动作标题 else '更新目标'
            阻塞原因文本=参数['blocked_reason'] if 'blocked_reason' in 参数 else None
            陈述=参数['objective'] if 'objective' in 参数 else None
            上限=参数['max_goal_rounds'] if 'max_goal_rounds' in 参数 else None
            if 有文本(阻塞原因文本):
                原文=阻塞原因文本
            elif 有文本(陈述):
                原文=陈述
            elif 有轮次上限(上限):
                原文=上限
            else:
                原文=参数['goal_id'] if 'goal_id' in 参数 else None
            return 呈现(标题,'other',原文)

        上下文.tools.登记(工具定义工具.定义工具({
            'name':'update_goal',
            'description':更新描述,
            'parameters':{
                'goal_id':{'type':'string','required':True,'description':'get_goal 返回的精确 id。'},
                'revision':{'type':'number','required':True,'description':'get_goal 返回的精确正修订号。'},
                'action':{
                    'type':'string',
                    'required':True,
                    'enum':list(更新动作),
                    'description':'edit、pause、resume、complete 或 blocked',
                },
                'objective':{'type':'string','description':'替换后的目标陈述；只在 action 为 edit 时有效。'},
                'max_goal_rounds':{'type':'number','description':'替换后的轮次上限；只在 action 为 edit 时有效。'},
                'blocked_reason':{'type':'string','description':'具体的阻塞条件；只在 action 为 blocked 时必填。'},
            },
            'output':目标输出,
            'execute':执行更新,
            'presentCall':呈现更新,
        }))

__all__=['权限','收尾','工具_目标插件']

default=工具_目标插件
