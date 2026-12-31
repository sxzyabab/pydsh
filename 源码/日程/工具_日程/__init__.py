'面向模型的 schedule_create、schedule_list、schedule_view 和 schedule_edit，叠在宿主 schedule 服务上'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated
lazy from . import (
    入参模式,
)
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from ...内核.工具 import 工具参数错误,线上键
lazy from ...子智能体.子智能体 import 委托深度工具
lazy from ..日程 import (
    墙钟工具,
    日程输入错误,
    日程规则非法,
    日程提示非法,
    日程时区非法,
    日程不在未来,
    日程时间越界,
    日程频率过高,
    日程子体拒绝,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行

__all__=['工具_日程插件']

class 日程工具面工具:
    '定时任务工具的渲染、呈现、错误收口与入参折叠'

    @staticmethod
    def 渲染取值(_参数:object,值:object)->list:
        '模型看到的正文是这份值的紧凑 JSON'
        return [{'type':'text','text':紧凑json编码(值)}]

    @staticmethod
    def 呈现(标题:str,种类:str,原始输入:object=None)->dict:
        '通用待处理卡片；给出原始输入时才放进卡片'
        卡片={'card':'generic','title':标题,'kind':种类}
        if 原始输入 is not None:
            卡片['rawInput']=原始输入
        return 卡片

    @staticmethod
    def 内部错误()->dict:
        '不宜对外披露的失败所用的稳定错误'
        return {'code':'internal_error','message':'日程操作失败。'}

    @staticmethod
    def 为调用方运行(执行:工具执行,允许码:list,操作:可调用)->dict:
        '无调用方，或失败码不在该工具声明范围内，都返回内部错误'
        智能体=执行.智能体
        if 智能体 is None:
            return 日程工具面工具.内部错误()
        if 委托深度工具.委托深度于(智能体)>0:
            return {'code':'subagent_session','message':'被委派的子智能体不能使用定时任务。'}
        try:
            return 操作(智能体)
        except 日程输入错误 as 错误:
            if isinstance(错误,日程规则非法):
                错误码='invalid_rule'
            elif isinstance(错误,日程提示非法):
                错误码='invalid_prompt'
            elif isinstance(错误,日程时区非法):
                错误码='invalid_time_zone'
            elif isinstance(错误,日程不在未来):
                错误码='not_future'
            elif isinstance(错误,日程时间越界):
                错误码='time_out_of_range'
            elif isinstance(错误,日程频率过高):
                错误码='frequency_too_high'
            elif isinstance(错误,日程子体拒绝):
                错误码='subagent_session'
            else:
                错误码=None
            #输出模式没声明的码不能到达模型
            if 错误码 is not None and 错误码 in 允许码:
                return {'code':错误码,'message':str(错误)}
            return 日程工具面工具.内部错误()
        except Exception:
            #存储和运行时失败不把内部细节交给模型
            return 日程工具面工具.内部错误()

    @staticmethod
    def 模型任务(项目:dict)->dict:
        '保留时机、目的地和修订时间，去掉宿主投递记账'
        记账字段=(
            'involvedSessionIds','createdAt','executionActive',
            'deliveryFloorEndsAt','lastDelivery',
        )
        结果={}
        for 字段名 in 项目:
            if 字段名 in 记账字段:
                continue
            结果[字段名]=项目[字段名]
        结果['scheduledAtLocal']=墙钟工具.格式化本地时间(项目,项目['scheduledAt'])
        if 'lastDelivery' in 项目 and 项目['lastDelivery'] is not None:
            投递=项目['lastDelivery']
            结果['lastDelivery']={
                'scheduledAt':投递['scheduledAt'],
                'deliveredAt':投递['deliveredAt'],
                'targetSessionId':投递['targetSessionId'],
            }
        return 结果

    @staticmethod
    def 目标请求(智能体:object,目标值:str)->dict:
        '把模型的目标选项解析成投递目的地；新建会话带上调用方的工作目录和预设'
        if 目标值=='this_session':
            return {'kind':'session','sessionId':智能体.session.id}
        创建={}
        头=智能体.session.header
        if 'cwd' in 头 and 头['cwd'] is not None:
            创建['cwd']=头['cwd']
        预设服务=智能体.ctx.获取服务('agentPresets',False)
        if 预设服务 is not None:
            预设=预设服务.已组合预设(智能体.ctx)
            if 预设 is not None:
                创建['agentPreset']=预设
        return {'kind':目标值,'create':创建}

    @staticmethod
    def 总是并发安全(_参数:object)->bool:
        '判断可并行会传入本次参数；列出和查看都不激活目标会话'
        return True

class 工具_日程插件:
    '挂载作用域解析到 schedule 后，登记四个定时任务工具和共享授权段落'
    依赖=['tools','systemPrompt']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '等到 schedule 服务后再写授权段落并登记工具'
        上下文=自身.上下文
        def 等到日程(日程上下文:上下文,*其余:object):
            'schedule 解析后登记；多出来的配置参数不使用'
            #上游 TOOL_SCHEDULE 的槽位，本地段落表没有这个键
            日程上下文.systemPrompt.段落(
                'tool:schedule',
                2500,
                入参模式.管理授权,
            )
            #宿主投递间隔在服务存活期间不变，目标说明只生成一次
            限额=日程上下文.schedule.获取投递限额()
            新会话间隔秒=限额['newSessionIntervalSeconds']
            if 新会话间隔秒<=入参模式.最短固定间隔秒:
                间隔说明=''
            elif 新会话间隔秒%60==0:
                间隔说明=f'，最多每 {新会话间隔秒//60} 分钟一次'
            else:
                间隔说明=f'，最多每 {新会话间隔秒} 秒一次'
            目标说明=('this_session 投递到本会话；'
                +'new_once 每次都投递到同一个新会话，并在首次投递时打开；'
                +'new 为每次投递打开一个不同的新会话'+间隔说明+'。'
                +'新会话使用本会话的工作目录和预设。'
                +'使用 this_session 或 new_once 时，一次投递会等到上一次结束，'
                +'其间错过的发生只投递最近一次。'
                +'提醒和对本对话的后续用 this_session；'
                +'独立工作（例如定期报告）以及用户要求新对话时，用 new_once 或 new。')

            @日程上下文.tools.登记(
                名称='schedule_create',
                描述=入参模式.创建说明,
                渲染=日程工具面工具.渲染取值,
                呈现调用=lambda 标题,指令,规则,目标: 日程工具面工具.呈现('创建定时任务','other',标题),
            )
            def 创建任务(
                标题:Annotated[str,线上键('title'),入参模式.标题帮助],
                指令:Annotated[str,线上键('prompt'),入参模式.指令帮助],
                规则:Annotated[str,线上键('rrule'),入参模式.规则帮助],
                目标:Annotated[str,线上键('target'),目标说明],
                *,
                执行,
            )->dict:
                '按 rrule 创建定时任务'
                def 操作(智能体:object)->dict:
                    '解析目标后交给 schedule.创建任务'
                    请求={
                        'title':标题,
                        'prompt':指令,
                        'timing':{'kind':'rrule','rrule':规则},
                        'target':日程工具面工具.目标请求(智能体,目标),
                    }
                    return 日程工具面工具.模型任务(日程上下文.schedule.创建任务(请求,智能体.session.id))
                return 日程工具面工具.为调用方运行(执行,入参模式.创建错误码,操作)

            @日程上下文.tools.登记(
                名称='schedule_list',
                描述=入参模式.列出说明,
                渲染=日程工具面工具.渲染取值,
                呈现调用=lambda 活动=None,条数=None,偏移=None: 日程工具面工具.呈现('列出定时任务','read'),
                可并行=日程工具面工具.总是并发安全,
            )
            def 列出任务(
                活动:Annotated[bool|None,线上键('active'),入参模式.活动筛选帮助]=None,
                条数:Annotated[int|None,线上键('limit'),入参模式.条数帮助]=None,
                偏移:Annotated[int|None,线上键('offset'),入参模式.偏移帮助]=None,
                *,
                执行,
            )->dict:
                '按分页条件列出宿主定时任务'
                def 操作(_智能体:object)->dict:
                    '只提交声明过的分页字段'
                    请求={}
                    if 活动 is not None:
                        请求['active']=活动
                    if 条数 is not None:
                        请求['limit']=条数
                    if 偏移 is not None:
                        请求['offset']=offset
                    页面=日程上下文.schedule.列出任务(请求)
                    项目列表=[]
                    for 项目 in 页面['items']:
                        项目列表.append(日程工具面工具.模型任务(项目))
                    return {'items':项目列表,
                        'shown':页面['shown'],
                        'total':页面['total'],
                        'limit':页面['limit'],
                        'offset':页面['offset']}
                return 日程工具面工具.为调用方运行(执行,入参模式.列出错误码,操作)

            @日程上下文.tools.登记(
                名称='schedule_get',
                描述=入参模式.查看说明,
                渲染=日程工具面工具.渲染取值,
                呈现调用=lambda 标识: 日程工具面工具.呈现('查看定时任务','read',标识),
                可并行=日程工具面工具.总是并发安全,
            )
            def 查看任务(
                标识:Annotated[str,线上键('id'),入参模式.标识帮助],
                *,
                执行,
            )->dict:
                '按 id 读取一条定时任务'
                def 操作(_智能体:object)->dict:
                    '目录项带 kind；未找到没有，原样返回'
                    结果=日程上下文.schedule.查看任务({'id':标识})
                    if 'kind' in 结果:
                        return 日程工具面工具.模型任务(结果)
                    return 结果
                return 日程工具面工具.为调用方运行(执行,入参模式.调用方错误码,操作)

            @日程上下文.tools.登记(
                名称='schedule_edit',
                描述=入参模式.编辑说明,
                渲染=日程工具面工具.渲染取值,
                呈现调用=lambda 标识,动作,标题=None,指令=None,规则=None,目标=None,活动=None,期望修订=None: 日程工具面工具.呈现('删除定时任务' if 动作=='delete' else '编辑定时任务','other',标识),
            )
            def 编辑任务(
                标识:Annotated[str,线上键('id'),入参模式.标识帮助],
                动作:Annotated[str,线上键('action'),入参模式.动作帮助],
                标题:Annotated[str|None,线上键('title'),入参模式.标题帮助]=None,
                指令:Annotated[str|None,线上键('prompt'),入参模式.新指令帮助]=None,
                规则:Annotated[str|None,线上键('rrule'),入参模式.编辑规则帮助]=None,
                目标:Annotated[str|None,线上键('target'),入参模式.编辑目标帮助]=None,
                活动:Annotated[bool|None,线上键('active'),入参模式.活动开关帮助]=None,
                期望修订:Annotated[str|None,线上键('expectedUpdatedAt'),入参模式.期望修订帮助]=None,
                *,
                执行,
            )->dict:
                '更新、暂停、恢复或删除一条定时任务'
                def 操作(智能体:object)->dict:
                    '选择器不合法时直接返回错误，不再调用服务'
                    if 动作=='delete':
                        for 字段值 in (标题,指令,规则,目标,活动):
                            if 字段值 is not None:
                                return {'code':'invalid_selector',
                                    'message':'delete 只接受 id、action 和 expectedUpdatedAt。'}
                        请求={'id':标识,'action':'delete'}
                    else:
                        补丁={}
                        if 标题 is not None:
                            补丁['title']=标题
                        if 指令 is not None:
                            补丁['prompt']=指令
                        if 规则 is not None:
                            补丁['timing']={'kind':'rrule','rrule':规则}
                        if 目标 is not None:
                            补丁['target']=日程工具面工具.目标请求(智能体,目标)
                        if 活动 is not None:
                            补丁['active']=活动
                        if len(补丁)==0:
                            return {'code':'invalid_selector',
                                'message':'update 至少需要 title、prompt、rrule、target 或 active 之一。'}
                        请求={'id':标识,'action':'update','patch':补丁}
                    if 期望修订 is not None:
                        请求['expectedUpdatedAt']=期望修订
                    结果=日程上下文.schedule.编辑任务(请求,智能体.session.id)
                    if 'kind' in 结果:
                        return 日程工具面工具.模型任务(结果)
                    return 结果
                return 日程工具面工具.为调用方运行(执行,入参模式.编辑错误码,操作)
        上下文.依赖启动(['schedule'],等到日程)

default=工具_日程插件
