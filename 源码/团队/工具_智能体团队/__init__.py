'''面向模型的共享任务板工具与协作指引。

工具始终登记；Team 选择关着时由各工具自己的执行体拒绝，绕不过去'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from ...内核.工具 import 工具参数错误,线上键
lazy from ..智能体团队 import 团队错误
lazy from ..智能体团队 import 创建任务请求,更新任务请求
lazy from .异常 import 工具团队错误,团队失败码工具
lazy from . import 异常
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行
    from ..智能体团队 import 团队任务视图

__all__=['工具_智能体团队插件']

策略=(
    '本会话可用智能体团队。\n\n'
    '团队负责人与所有队友共享同一工作目录和文件系统。编辑会立刻'
    '对每个成员可见。把写入工作拆到互不相交的范围，在共享'
    '任务上记录预期写入范围，工作必须有序时使用任务依赖。写入范围重叠只是建议，不是锁。\n\n'
    '指派或筛选共享任务的 owner 时，使用 subagent、subagent_fork 或 list_agents 返回的名称。'
    '根可以把任务改派给自己或任何可继续的后代；其他智能体自己认领'
    '就绪任务。共享任务的流程是 list、get、用当前修订 claim、完成工作、然后 complete。'
    '任务变为就绪不会启动 owner。根智能体必须等必要的'
    '队友结束，再给出最终回答。\n\n'
    '任务变更不会结束 wait_agent 调用，不会添加收件箱消息，也不会启动空闲智能体。当另一个智能体需要就任务采取行动时，使用 send_message。'
)

任务视图模式={
    'type':'object',
    'additionalProperties':False,
    'properties':{
        'id':{'type':'string','required':True},
        'revision':{'type':'integer','required':True},
        'subject':{'type':'string','required':True},
        'description':{'type':'string','required':True},
        'status':{'type':'string','required':True,'enum':['pending','in_progress','completed','deleted']},
        'owner':{'type':'string'},
        'blockedBy':{'type':'array','required':True,'items':{'type':'string'}},
        'writeScopes':{'type':'array','required':True,'items':{'type':'string'}},
        'ready':{'type':'boolean','required':True},
        'writeScopeWarnings':{'type':'array','required':True,'items':{'type':'string'}},
    },
}

任务列表值模式={
    'type':'object',
    'additionalProperties':False,
    'properties':{
        'tasks':{'type':'array','required':True,'items':任务视图模式},
        'nextCursor':{'type':'integer'},
    },
}


class 团队任务工具:
    '面向模型的任务板工具共用的渲染、点名、调用方与并行判定'

    @staticmethod
    def 紧凑json渲染(_参数:object,结果值:object)->list:
        '把结构化结果渲染成紧凑 JSON 文本块'
        return [{'type':'text','text':紧凑json编码(结果值)}]

    @staticmethod
    def 点名任务(任务:团队任务视图)->dict:
        '把保存的 owner 身份与名字换成面向模型的单个 owner 目标'
        视图=任务.转字典()
        if 'ownerId' in 视图:
            视图.pop('ownerId')
        身份名=None
        if 'ownerName' in 视图:
            身份名=视图.pop('ownerName')
        elif 任务.所有者标识 is not None:
            身份名=任务.所有者标识
        if 身份名 is not None:
            视图['owner']=身份名
        return 视图

    @staticmethod
    def 取调用方(上下文:上下文,执行:工具执行,工具名:str)->object:
        '取回作用域工具保证存在的精确调用方，并确认这棵树开启了 Team'
        if 执行.智能体 is None:
            raise 工具团队错误(f'{工具名} 需要一个发起调用的智能体','TOOL_CONTEXT_UNAVAILABLE')
        if not 上下文.agentTeams.试是否启用(执行.智能体):
            raise 工具团队错误('本会话未开启 Agent Teams；使用共享任务板前请先开启。','TEAM_DISABLED')
        return 执行.智能体

    @staticmethod
    def 总是可并行(参数:object)->bool:
        '任务板读取不追加日志，可与其他调用并发'
        return True


class 工具_智能体团队插件:
    '登记 team:policy 段落与四个任务工具'
    依赖=['agentTeams','tools','systemPrompt']

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '加载时登记 team:policy 和四个任务工具'
        上下文=自身.上下文
        #登记 team:policy
        def 段落文本(组装上下文:dict)->str:
            'Team 选择关着时不给指引'
            智能体=组装上下文['agent'] if 'agent' in 组装上下文 else None
            if 智能体 is None:
                return ''
            return 策略 if 上下文.agentTeams.试是否启用(智能体) else ''

        上下文.systemPrompt.段落(
            'team:policy',
            上下文.systemPrompt.获取段落顺序('TEAM_POLICY'),
            段落文本,
        )

        #登记 team_task_create
        @上下文.tools.登记(
            名称='team_task_create',
            描述='在共享团队任务板上创建一条尚无 owner 的 pending 任务。',
            渲染=团队任务工具.紧凑json渲染,
        )
        def 创建任务(
            标题:Annotated[str,线上键('subject'),'简短的任务标题。'],
            详情:Annotated[str,线上键('description'),'完整的任务细节和验收标准。'],
            阻塞项:Annotated[list|None,线上键('blocked_by'),'必须先完成的任务 id。']=None,
            写范围:Annotated[list|None,线上键('write_scopes'),'本任务预期修改的、相对工作区的文件或目录前缀，仅供参考。']=None,
            *,
            执行,
        )->dict:
            '创建一条无主待办'
            调用方=团队任务工具.取调用方(上下文,执行,'team_task_create')
            请求=创建任务请求(
                标题,详情,
                () if 阻塞项 is None else tuple(阻塞项),
                () if 写范围 is None else tuple(写范围),
            )
            try:
                return 团队任务工具.点名任务(上下文.agentTeams.创建任务(调用方,请求))
            except 团队错误 as 错误:
                raise 工具团队错误(str(错误),团队失败码工具.取团队失败码(错误)) from 错误

        #登记 team_task_list，读取标成可并行
        @上下文.tools.登记(
            名称='team_task_list',
            描述='列出共享任务，包括就绪状态、owner、修订、阻塞项和写入范围警告。',
            渲染=团队任务工具.紧凑json渲染,
            可并行=团队任务工具.总是可并行,
        )
        def 列出任务(
            状态:Annotated[str|None,线上键('status'),'可选的精确状态筛选。']=None,
            所有者:Annotated[str|None,线上键('owner'),'可选的 owner 智能体名筛选；不能与 unowned 同时使用。']=None,
            只看无主:Annotated[bool|None,线上键('unowned'),'按是否没有 owner 筛选任务；不能与 owner 同时使用。']=None,
            只看就绪:Annotated[bool|None,线上键('ready'),'可选的就绪筛选。']=None,
            游标:Annotated[int|None,线上键('cursor'),'从 0 起算的结果偏移。默认 0。']=None,
            条数:Annotated[int|None,线上键('limit'),'行数，1 到 100。默认 50。']=None,
            *,
            执行,
        )->dict:
            '按条件筛选并分页列出共享任务'
            #游标、条数先卡住范围；所有者与只看无主不能同时给
            收游标=0 if 游标 is None else 游标
            收条数=50 if 条数 is None else 条数
            if isinstance(收游标,bool) or not isinstance(收游标,int) or 收游标<0:
                raise 工具参数错误(['cursor 必须是非负整数'])
            if isinstance(收条数,bool) or not isinstance(收条数,int) or 收条数<1 or 收条数>100:
                raise 工具参数错误(['limit 必须是 1 到 100 之间的整数'])
            if 所有者 is not None and 只看无主 is not None:
                raise 工具参数错误(['owner 筛选与 unowned 筛选不能同时给'])
            #状态、所有者、无主、就绪四项各自独立
            try:
                任务列表=上下文.agentTeams.列出任务(团队任务工具.取调用方(上下文,执行,'team_task_list'))
                全部=[团队任务工具.点名任务(任务) for 任务 in 任务列表]
            except 团队错误 as 错误:
                raise 工具团队错误(str(错误),团队失败码工具.取团队失败码(错误)) from 错误
            筛过=[]
            for 任务 in 全部:
                if 状态 is not None and 任务['status']!=状态:
                    continue
                if 所有者 is not None and ('owner' not in 任务 or 任务['owner']!=所有者):
                    continue
                if 只看无主 is not None and ('owner' in 任务)==只看无主:
                    continue
                if 只看就绪 is not None and 任务['ready']!=只看就绪:
                    continue
                筛过.append(任务)
            #这一页没盖住剩余任务时才给 nextCursor
            结果={'tasks':筛过[收游标:收游标+收条数]}
            if 收游标+收条数<len(筛过):
                结果['nextCursor']=收游标+收条数
            return 结果

        #登记 team_task_get
        @上下文.tools.登记(
            名称='team_task_get',
            描述='在修改或执行之前，读取一条共享任务的完整最新值。',
            渲染=团队任务工具.紧凑json渲染,
            可并行=团队任务工具.总是可并行,
        )
        def 获取任务(
            任务标识:Annotated[str,线上键('task_id'),'共享任务 id。'],
            *,
            执行,
        )->dict:
            '读取一条共享任务的完整最新值'
            调用方=团队任务工具.取调用方(上下文,执行,'team_task_get')
            try:
                return 团队任务工具.点名任务(上下文.agentTeams.获取任务(调用方,任务标识))
            except 团队错误 as 错误:
                raise 工具团队错误(str(错误),团队失败码工具.取团队失败码(错误)) from 错误

        #登记 team_task_update
        @上下文.tools.登记(
            名称='team_task_update',
            描述='用 team_task_get 或 team_task_list 得到的最新修订，对共享任务动作做比较并设置。',
            渲染=团队任务工具.紧凑json渲染,
        )
        def 更新任务(
            任务标识:Annotated[str,线上键('task_id'),'共享任务 id。'],
            期望修订:Annotated[int,线上键('expected_revision'),'用作比较并设置前提的当前任务修订。'],
            动作:Annotated[str,线上键('action'),'要应用的任务转换。'],
            标题:Annotated[str|None,线上键('subject'),'edit 时替换的标题。']=None,
            详情:Annotated[str|None,线上键('description'),'edit 时替换的细节。']=None,
            阻塞项:Annotated[list|None,线上键('blocked_by'),'set_dependencies 的完整阻塞列表。']=None,
            写范围:Annotated[list|None,线上键('write_scopes'),'edit 时替换的建议写入范围。']=None,
            所有者:Annotated[str|None,线上键('owner'),'仅根可改派的成员目标，来自 subagent 或 list_agents；省略则取消指派。']=None,
            *,
            执行,
        )->dict:
            '用最新修订做共享任务的比较交换动作'
            调用方=团队任务工具.取调用方(上下文,执行,'team_task_update')
            请求=更新任务请求(
                任务标识,期望修订,动作,
                标题,详情,所有者,
                None if 阻塞项 is None else tuple(阻塞项),
                None if 写范围 is None else tuple(写范围),
            )
            try:
                return 团队任务工具.点名任务(上下文.agentTeams.更新任务(调用方,请求))
            except 团队错误 as 错误:
                raise 工具团队错误(str(错误),团队失败码工具.取团队失败码(错误)) from 错误

        return 创建任务,列出任务,获取任务,更新任务

default=工具_智能体团队插件
