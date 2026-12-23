'''面向模型的共享任务板工具与协作指引。

工具始终登记；Team 选择关着时由各工具自己的执行体拒绝，绕不过去'''
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...基础设施.通用工具 import 紧凑json编码
from ...内核.工具 import 工具定义工具,工具参数错误
from ..智能体团队 import 团队错误
from ..智能体团队 import 创建任务请求,更新任务请求
from .异常 import 工具团队错误,取团队失败码
from . import 异常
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


def 紧凑json输出(模式:dict)->dict:
    '声明一份规范输出 schema，并以紧凑面向模型的 JSON 渲染'
    def 渲染(_参数:object,结果值:object)->list:
        '把结构化结果渲染成紧凑 JSON 文本块'
        return [{'type':'text','text':紧凑json编码(结果值)}]
    return {'schema':模式,'render':渲染}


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


def 取调用方(上下文:上下文,执行:工具执行,工具名:str)->object:
    '取回作用域工具保证存在的精确调用方，并确认这棵树开启了 Team'
    if 执行.智能体 is None:
        raise 工具团队错误(f'{工具名} 需要一个发起调用的智能体','TOOL_CONTEXT_UNAVAILABLE')
    if not 上下文.agentTeams.试是否启用(执行.智能体):
        raise 工具团队错误('本会话未开启 Agent Teams；使用共享任务板前请先开启。','TEAM_DISABLED')
    return 执行.智能体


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

        上下文.systemPrompt.段落({
            'name':'team:policy',
            'order':上下文.systemPrompt.获取段落顺序('TEAM_POLICY'),
            'text':段落文本,
        })

        #登记 team_task_create
        def 执行创建(参数:dict,执行:工具执行)->dict:
            '创建一条无主待办'
            调用方=取调用方(上下文,执行,'team_task_create')
            阻塞=()
            if 'blocked_by' in 参数 and 参数['blocked_by'] is not None:
                阻塞=tuple(参数['blocked_by'])
            写范围=()
            if 'write_scopes' in 参数 and 参数['write_scopes'] is not None:
                写范围=tuple(参数['write_scopes'])
            请求=创建任务请求(参数['subject'],参数['description'],阻塞,写范围)
            try:
                return 点名任务(上下文.agentTeams.创建任务(调用方,请求))
            except 团队错误 as 错误:
                raise 工具团队错误(str(错误),取团队失败码(错误)) from 错误

        上下文.tools.登记(工具定义工具.定义工具({
            'name':'team_task_create',
            'description':'在共享团队任务板上创建一条尚无 owner 的 pending 任务。',
            'parameters':{
                'subject':{'type':'string','required':True,'description':'简短的任务标题。'},
                'description':{'type':'string','required':True,'description':'完整的任务细节和验收标准。'},
                'blocked_by':{'type':'array','items':{'type':'string'},'description':'必须先完成的任务 id。'},
                'write_scopes':{
                    'type':'array',
                    'items':{'type':'string'},
                    'description':'本任务预期修改的、相对工作区的文件或目录前缀，仅供参考。',
                },
            },
            'output':紧凑json输出(任务视图模式),
            'execute':执行创建,
        }))

        #登记 team_task_list，读取标成可并行
        def 执行列出(参数:dict,执行:工具执行)->dict:
            '按条件筛选并分页列出共享任务'
            #cursor、limit 先卡住范围；owner 与 unowned 不能同时给
            游标=参数['cursor'] if 'cursor' in 参数 else 0
            页大小=参数['limit'] if 'limit' in 参数 else 50
            if isinstance(游标,bool) or not isinstance(游标,int) or 游标<0:
                raise 工具参数错误(['cursor 必须是非负整数'])
            if isinstance(页大小,bool) or not isinstance(页大小,int) or 页大小<1 or 页大小>100:
                raise 工具参数错误(['limit 必须是 1 到 100 之间的整数'])
            有所有者='owner' in 参数 and 参数['owner'] is not None
            有无主='unowned' in 参数 and 参数['unowned'] is not None
            if 有所有者 and 有无主:
                raise 工具参数错误(['owner 筛选与 unowned 筛选不能同时给'])
            #状态、owner、无主、就绪四项各自独立
            try:
                任务列表=上下文.agentTeams.列出任务(取调用方(上下文,执行,'team_task_list'))
                全部=[点名任务(任务) for 任务 in 任务列表]
            except 团队错误 as 错误:
                raise 工具团队错误(str(错误),取团队失败码(错误)) from 错误
            筛过=[]
            for 任务 in 全部:
                if 'status' in 参数 and 参数['status'] is not None and 任务['status']!=参数['status']:
                    continue
                if 有所有者 and ('owner' not in 任务 or 任务['owner']!=参数['owner']):
                    continue
                if 有无主 and ('owner' in 任务)==参数['unowned']:
                    continue
                if 'ready' in 参数 and 参数['ready'] is not None and 任务['ready']!=参数['ready']:
                    continue
                筛过.append(任务)
            #这一页没盖住剩余任务时才给 nextCursor
            结果={'tasks':筛过[游标:游标+页大小]}
            if 游标+页大小<len(筛过):
                结果['nextCursor']=游标+页大小
            return 结果

        上下文.tools.登记(工具定义工具.定义工具({
            'name':'team_task_list',
            'description':'列出共享任务，包括就绪状态、owner、修订、阻塞项和写入范围警告。',
            'parameters':{
                'status':{
                    'type':'string',
                    'enum':['pending','in_progress','completed'],
                    'description':'可选的精确状态筛选。',
                },
                'owner':{'type':'string','description':'可选的 owner 智能体名筛选；不能与 unowned 同时使用。'},
                'unowned':{'type':'boolean','description':'按是否没有 owner 筛选任务；不能与 owner 同时使用。'},
                'ready':{'type':'boolean','description':'可选的就绪筛选。'},
                'cursor':{'type':'integer','description':'从 0 起算的结果偏移。默认 0。'},
                'limit':{'type':'integer','description':'行数，1 到 100。默认 50。'},
            },
            'output':紧凑json输出(任务列表值模式),
            'isConcurrencySafe':总是可并行,
            'execute':执行列出,
        }))

        #登记 team_task_get
        def 执行获取(参数:dict,执行:工具执行)->dict:
            '读取一条共享任务的完整最新值'
            调用方=取调用方(上下文,执行,'team_task_get')
            try:
                return 点名任务(上下文.agentTeams.获取任务(调用方,参数['task_id']))
            except 团队错误 as 错误:
                raise 工具团队错误(str(错误),取团队失败码(错误)) from 错误

        上下文.tools.登记(工具定义工具.定义工具({
            'name':'team_task_get',
            'description':'在修改或执行之前，读取一条共享任务的完整最新值。',
            'parameters':{
                'task_id':{'type':'string','required':True,'description':'共享任务 id。'},
            },
            'output':紧凑json输出(任务视图模式),
            'isConcurrencySafe':总是可并行,
            'execute':执行获取,
        }))

        #登记 team_task_update
        def 执行更新(参数:dict,执行:工具执行)->dict:
            '用最新 revision 做共享任务的比较交换动作'
            调用方=取调用方(上下文,执行,'team_task_update')
            标题=参数['subject'] if 'subject' in 参数 else None
            详情=参数['description'] if 'description' in 参数 else None
            所有者=参数['owner'] if 'owner' in 参数 else None
            阻塞=None
            if 'blocked_by' in 参数 and 参数['blocked_by'] is not None:
                阻塞=tuple(参数['blocked_by'])
            写范围=None
            if 'write_scopes' in 参数 and 参数['write_scopes'] is not None:
                写范围=tuple(参数['write_scopes'])
            请求=更新任务请求(
                参数['task_id'],参数['expected_revision'],参数['action'],
                标题,详情,所有者,阻塞,写范围,
            )
            try:
                return 点名任务(上下文.agentTeams.更新任务(调用方,请求))
            except 团队错误 as 错误:
                raise 工具团队错误(str(错误),取团队失败码(错误)) from 错误

        上下文.tools.登记(工具定义工具.定义工具({
            'name':'team_task_update',
            'description':'用 team_task_get 或 team_task_list 得到的最新修订，对共享任务动作做比较并设置。',
            'parameters':{
                'task_id':{'type':'string','required':True,'description':'共享任务 id。'},
                'expected_revision':{'type':'integer','required':True,'description':'用作比较并设置前提的当前任务修订。'},
                'action':{
                    'type':'string',
                    'required':True,
                    'enum':['claim','release','edit','set_dependencies','complete','reopen','reassign','delete'],
                    'description':'要应用的任务转换。',
                },
                'subject':{'type':'string','description':'edit 时替换的标题。'},
                'description':{'type':'string','description':'edit 时替换的细节。'},
                'blocked_by':{'type':'array','items':{'type':'string'},'description':'set_dependencies 的完整阻塞列表。'},
                'write_scopes':{'type':'array','items':{'type':'string'},'description':'edit 时替换的建议写入范围。'},
                'owner':{'type':'string','description':'仅根可改派的成员目标，来自 subagent 或 list_agents；省略则取消指派。'},
            },
            'output':紧凑json输出(任务视图模式),
            'execute':执行更新,
        }))

default=工具_智能体团队插件
