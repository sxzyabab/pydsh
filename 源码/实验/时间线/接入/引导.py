'系统提示里的计划说明，以及在时间线接管时蒙上待办工具'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import json
from ....内核.作用域 import 作用域父链
from ..协作.委派 import 委派工具
from ..策略.策略 import 策略工具
from ..任务.进度 import 任务进度工具
from ..任务.优先级 import 任务优先级工具
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....内核.工具 import 工具执行
    from ....内核.会话 import 会话,会话事件
    from ....内核.作用域 import 作用域载体
    from ..策略.配置 import 实时配置
    from ..存储.存储 import 时间线存储
    from ..记录.校验任务 import 时间线任务

__all__=['引导工具']

上下文条数=12
说明上限=160
计划说明=(
    '## Task planning with Timeline\n\n'
    "Before substantive multi-step work, reuse the goal's tree or start one "
    'with timeline_tree. Group work by deliverable and split large steps into '
    'checkable child tasks. Use timeline_tasks at meaningful checkpoints to '
    'update leaves and revise the tree as scope changes. Preserve completed work.\n\n'
    'Before a final answer on planned work, save progress and call timeline_pull '
    'for that goal. Continue eligible work in scope and repeat the check. '
    'Recheck blocked dependencies once and record remaining blockers. Resume '
    'paused work only at the user\'s request.\n\n'
    'Own the shared tree. Save tasks before delegating. Include '
    '"Timeline: tree=<id>; tasks=<ids>", scope, and completion criteria in '
    'assignments and reassignments. Relay relevant discussions and pause/continue '
    'requests. Save worker progress and blockers, verify results before marking '
    'tasks done, and save shared replies yourself. Save progress and yield when '
    'waiting for workers.\n\n'
    'Interval reports run independently when enabled. Keep replies focused on '
    "the user's work."
)
工作者说明=(
    '## Shared task planning\n'
    'The manager owns the shared Timeline tree. At milestones, blockers, and '
    'completion, report the assigned tree/task IDs, verified results, and '
    'remaining work to your parent through normal agent messages. Ask for missing '
    'IDs at the first checkpoint. Follow the latest assignment and pause/continue '
    'requests at safe checkpoints. Send discussion findings to your parent for a '
    'saved reply. Pass the same references if you delegate further.'
)


class 引导工具:
    '系统提示计划说明、轮次快照与待办工具蒙面'
    @staticmethod
    def 安装(上下文:上下文,配置:实时配置,存储:时间线存储,拥有:可调用):
        '一轮开始时拍一份计划。待办在时间线拥有这个智能体时被蒙住'
        快照={}

        def 段落文本(组装:object)->str:
            '工作者和管理者看到不同的计划说明'
            智能体=组装.get('agent') if isinstance(组装,dict) else None
            if 委派工具.是工作者(智能体):
                return 工作者说明
            return 计划说明+'\n\n'+策略工具.任务语言说明(配置.语言,配置.界面语言)

        def 状态文本(组装:object)->str:
            '这一轮的第一次组装留下快照，后面的步不再改写'
            智能体=组装.get('agent') if isinstance(组装,dict) else None
            if 智能体 is None:
                return ''
            if 智能体 in 快照:
                return 快照[智能体]
            if 委派工具.是工作者(智能体):
                文本=委派工具.委派上下文(上下文,智能体,存储)
            elif not 存储.可用(智能体.session):
                文本=(
                    'Timeline storage is unavailable. Continue ordinary work and '
                    'report the error; preserve saved plans instead of creating replacements.'
                )
            else:
                文本=引导工具.计划文本(存储.状态于(智能体.session)['view'])
            快照[智能体]=文本
            return 文本

        上下文.systemPrompt.段落({
            'name':'timeline:planning',
            'order':120,
            'text':段落文本,
            'interpolate':False,
        })
        上下文.systemPrompt.上下文({
            'name':'timeline:state',
            'order':120,
            'required':True,
            'interpolate':False,
            'text':状态文本,
        })

        def 轮次结束(会话:会话,_事件:会话事件):
            '下一轮重新拍计划'
            丢掉=[]
            for 智能体 in 快照:
                if 智能体.session is 会话:
                    丢掉.append(智能体)
            for 智能体 in 丢掉:
                快照.pop(智能体,None)

        def 已拆除(派发对象:作用域载体,载荷:dict):
            '智能体走了就丢掉它的快照和待办面具'
            智能体=载荷['agent']
            快照.pop(智能体,None)
            卸下=面具.pop(智能体,None)
            if 卸下 is not None:
                卸下()

        上下文.监听('session/event',引导工具.只在轮次结束(轮次结束),{'全局':True})
        面具={}
        盒子={'刷新中':False,'已卸':False}

        def 刷新(*_位置参数:object):
            '允许待办时摘掉面具。否则给拥有且存储可用的智能体蒙上 todo_write'
            if 盒子['刷新中'] or 盒子['已卸']:
                return
            盒子['刷新中']=True
            try:
                if 配置.允许待办:
                    for 卸下 in list(面具.values()):
                        卸下()
                    面具.clear()
                    return
                for 智能体,卸下 in list(面具.items()):
                    if 拥有(智能体) and 存储.可用(智能体.session):
                        continue
                    卸下()
                    面具.pop(智能体,None)
                for 智能体 in 上下文.agents.列出():
                    if not 拥有(智能体) or not 存储.可用(智能体.session):
                        continue
                    if 智能体 in 面具:
                        continue
                    if 上下文.tools.获取('todo_write',智能体) is None:
                        continue
                    if 上下文.tools.获取('todo_write',作用域父链.获取作用域父(智能体)) is None:
                        continue
                    面具[智能体]=智能体.ctx.tools.限制({'deny':['todo_write']})
            finally:
                盒子['刷新中']=False

        def 清掉()->可调用:
            '卸下时摘掉待办面具'
            def 拆除():
                '标记卸下并摘掉'
                盒子['已卸']=True
                for 卸下 in list(面具.values()):
                    卸下()
                面具.clear()
            return 拆除

        上下文.副作用(清掉,'timeline: Todo masks')

        def 创建(派发对象:作用域载体,_载荷:object):
            '新智能体出现后重算待办面具'
            刷新()

        上下文.监听('agent/created',创建,{'全局':True})
        上下文.监听('tools/change',刷新,{'全局':True})
        上下文.监听('loader/volatile-update',刷新)
        上下文.监听('agent/disposed',已拆除,{'全局':True})

        def 守卫(执行:工具执行)->dict|None:
            '旧对话里的 todo_write 也不再执行第二份任务清单'
            if 执行.工具名!='todo_write' or 配置.允许待办 or 执行.智能体 is None:
                return None
            if not 拥有(执行.智能体) or not 存储.可用(执行.智能体.session):
                return None
            if 委派工具.是工作者(执行.智能体):
                原因='The delegating agent owns the shared task tree. Report progress and blockers to your parent.'
            else:
                原因='Timeline replaces Todo. Use timeline_tree and timeline_tasks.'
            return {
                'reason':原因,
                'info':{'name':'TimelineError','code':'TIMELINE_TOOL_UNAVAILABLE'},
            }

        上下文.tools.守卫(守卫)
        刷新()

    @staticmethod
    def 只在轮次结束(回调:可调用)->可调用:
        'session/event 里只把 turn/end 交给快照清理'
        def 听到(派发对象:作用域载体,会话:会话,事件:会话事件):
            '轮次结束才清这一会话的快照'
            if 事件.类型=='turn/end':
                回调(会话,事件)
        return 听到

    @staticmethod
    def 计划文本(视图:dict)->str:
        '轮次开始时的短计划。模型可以再调工具读全量'
        树表=[]
        for 树 in 视图['trees']:
            树表.append(引导工具.树摘要(树,视图['activeTreeId']))
        未回复=[]
        for 批注 in 视图['annotations']:
            if 批注.回复 is not None:
                continue
            控制=批注.控制
            if 控制 is None or 控制.结局 is None:
                未回复.append(批注)
        优先=任务优先级工具.优先任务(视图['trees'])
        if len(树表)==0 and len(未回复)==0:
            return ''
        体={'selectedTree':视图['activeTreeId'],'trees':树表}
        if len(优先)>0:
            体['priorities']=优先
        if len(未回复)>0:
            打开=[]
            for 批注 in 未回复[:上下文条数]:
                一行={'id':批注.标识,'target':批注.目标.到字典()}
                if 批注.控制 is not None:
                    一行['requestedAction']=批注.控制.动作
                打开.append(一行)
            体['openAnnotations']=打开
        文本='Current Timeline plan (turn-start state, not a new request): '+json.dumps(体,ensure_ascii=False)
        if len(未回复)>0:
            文本+=(
                '\nAddress open discussions at a safe checkpoint. Use timeline_read '
                'with annotation set to the ID if you need the full message or context. '
                'Save replies with timeline_reply. Apply pause or continue to the '
                'requested scope before confirming it.'
            )
        return 文本

    @staticmethod
    def 树摘要(树:dict,活动标识:object)->dict:
        '选中的树带未完成叶子和它们的组。其他树只留标识和状态'
        优先级=任务优先级工具.有效优先级(树['tasks'])
        父级=set()
        for 任务 in 树['tasks']:
            if 任务.状态!='retired':
                父级.add(任务.父级)
        未完成=[]
        for 任务 in 树['tasks']:
            if 任务.标识 in 父级:
                continue
            if 任务.状态 in ('done','retired'):
                continue
            未完成.append(任务)
        未完成.sort(key=引导工具.优先级排序(优先级))
        根=任务进度工具.度量全部(树['tasks']).获取(None)
        行={'id':树['id'],'title':树['title'],'status':'pending' if 根 is None else 根.状态}
        if len(未完成)>0:
            行['unfinished']=len(未完成)
        if 树['id']!=活动标识:
            return 行
        选中=未完成[:上下文条数]
        按标识={任务.标识:任务 for 任务 in 树['tasks']}
        组标识=set()
        for 任务 in 选中:
            父=任务.父级
            while 父 is not None and 父 not in 组标识 and len(组标识)<上下文条数:
                组标识.add(父)
                祖先=按标识.get(父)
                父=None if 祖先 is None else 祖先.父级
        if len(组标识)>0:
            组表=[]
            for 任务 in 树['tasks']:
                if 任务.标识 not in 组标识:
                    continue
                一组={'id':任务.标识,'title':任务.标题}
                if 任务.父级 is not None:
                    一组['parent']=任务.父级
                组表.append(一组)
            行['groups']=组表
        任务行=[]
        for 任务 in 选中:
            一条={'id':任务.标识,'title':任务.标题,'status':任务.状态}
            if 任务.父级 is not None:
                一条['parent']=任务.父级
            if not (任务.完成[0]==0 and 任务.完成[1]==1):
                一条['done']=[任务.完成[0],任务.完成[1]]
            if len(任务.笔记)>0:
                一条['note']=任务.笔记[:说明上限]
            这一项=优先级.get(任务.标识)
            if 这一项 is not None:
                一条['priority']=这一项
            任务行.append(一条)
        行['tasks']=任务行
        return 行

    @staticmethod
    def 优先级排序(优先级:dict)->可调用:
        '没写优先级的排在 P0 到 P3 后面'
        def 键(任务:时间线任务)->str:
            '排序键'
            值=优先级.get(任务.标识)
            if 值 is None:
                return 'P4'
            return 值
        return 键
