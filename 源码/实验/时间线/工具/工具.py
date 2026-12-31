'计划、阅读和回复讨论。用户自己的编辑不从这些工具进去'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查,Annotated
lazy import hashlib,json
lazy from ....基础设施.通用工具 import 当前毫秒
lazy from ....内核.工具 import 线上键
lazy from ....工具.值 import 字段要求工具
lazy from ..异常 import 时间线错误,时间线持久化不可用,记录无效
lazy from ..记录.记录 import 记录工具
lazy from ..记录.校验任务 import 任务校验工具
lazy from ..任务.任务 import 任务图工具
lazy from ..任务.回执 import 任务回执工具
lazy from ..任务.进度 import 任务进度工具
lazy from ..任务.优先级 import 任务优先级工具
lazy from .基础 import 文本输出,任务输出
lazy from .可读 import 可读视图工具
lazy from .任务 import 任务工具,任务补丁
lazy from .拉取 import 拉取工具
lazy from .阅读 import 阅读工具
编码=json.dumps
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ..策略.配置 import 实时配置
    from ..存储.存储 import 时间线存储

__all__=['计划工具']


class 计划工具:
    '登记五件计划工具。任务说明会带上当前的写作要求'
    @staticmethod
    def 安装(上下文:上下文,配置:实时配置,存储:时间线存储):
        '登记五件计划工具。任务说明会带上当前的写作要求'
        def 渲染(_参数:object,值:文本输出)->list:
            '工具结果给模型的是一段文本'
            return [{'type':'text','text':值.内容}]

        def 呈现树(动作:str,标识:str|None,标题:str|None,说明:str|None)->dict:
            '树工具的卡片标题'
            原始=标题 if 标题 is not None else 标识
            return {
                'card':'generic',
                'title':'时间线任务树',
                'kind':'other',
                'rawInput':原始,
            }

        @上下文.tools.登记(
            名称='timeline_tree',
            描述='开始并选中一棵新任务树，或为当前目标选中一棵已有的树。用 timeline_tasks 添加或编辑任务。',
            渲染=渲染,
            呈现调用=呈现树,
        )
        def 任务树(
            动作:Annotated[str,线上键('action'),'start 开始新树，select 选中已有树。'],
            标识:Annotated[str|None,线上键('id'),'已有的树 ID。select 必填。宿主在 start 时分配 ID。']=None,
            标题:Annotated[str|None,线上键('title'),'仅用于 start。必填的简短目标标签，通常 2 到 5 个词，最多 120 个字符。']=None,
            说明:Annotated[str|None,线上键('description'),'仅用于 start。可选目的，最多 320 个字符。']=None,
            *,
            执行,
        )->文本输出:
            '新建或选中一棵树。新标识由宿主分配'
            if 执行.智能体 is None:
                raise 时间线错误('timeline_tree 需要一个智能体会话')
            会话=执行.智能体.session
            if not 上下文.sessions.落盘(会话):
                raise 时间线持久化不可用('时间线需要耐久的会话存储')
            if 动作=='start':
                if isinstance(标识,str) and 标识.strip()!='':
                    raise 时间线错误('新树的标识由宿主分配')
                收标题=可读视图工具.参数文本(标题,1,120,'title')
                收说明=可读视图工具.参数文本(说明 or '',0,320,'description')
                树标识=任务校验工具.校验树标识(记录工具.新建标识('tree',hashlib.sha256(执行.调用号.encode('utf-8')).hexdigest()))

                def 写下(状态:dict)->dict|None:
                    '同一次调用重试不再建第二棵'
                    for 调用 in 状态['calls']:
                        if 调用['id']==执行.调用号:
                            return None
                    已有=any(树['id']==树标识 for 树 in 状态['view']['trees'])
                    if not 已有 and len(状态['view']['trees'])>=配置.树上限:
                        raise 时间线错误('最多 '+str(配置.树上限)+' 棵任务树')
                    if 已有:
                        return None
                    return {
                        'version':1,
                        'sessionId':会话.id,
                        'callId':执行.调用号,
                        'tree':{
                            'id':树标识,
                            'title':收标题,
                            'description':收说明,
                            'tasks':[],
                            'createdAt':当前毫秒(),
                        },
                    }

                存储.追加(会话,'plugin:timeline/tree',写下)
            else:
                if 标题 is not None or 说明 is not None:
                    raise 时间线错误('选择只接受标识')
                try:
                    树标识=任务校验工具.校验树标识(标识)
                except 记录无效 as 错误:
                    raise 时间线错误('id：'+str(错误)) from 错误

                def 选中(状态:dict)->dict|None:
                    '同一次调用不重复选'
                    for 调用 in 状态['calls']:
                        if 调用['id']==执行.调用号:
                            return None
                    if not any(树['id']==树标识 for 树 in 状态['view']['trees']):
                        raise 时间线错误('未知的任务树')
                    return {
                        'version':1,
                        'sessionId':会话.id,
                        'callId':执行.调用号,
                        'treeId':树标识,
                    }

                存储.追加(会话,'plugin:timeline/select',选中)
            视图=存储.状态于(会话)['view']
            return 文本输出(json.dumps({
                'activeTree':视图['activeTreeId'],
                'trees':[{'id':树['id'],'title':树['title']} for 树 in 视图['trees']],
            },ensure_ascii=False))

        原文=任务工具.原文说明()

        def 说明提供方()->str:
            '模型可见说明：基础说明后面按配置追加写作要求'
            提示=配置.任务提示.strip()
            if 提示=='':
                return 原文
            return 原文+'\n\n任务写作要求：\n'+提示

        def 元数据(_参数:object,值:任务输出)->dict:
            '卡片读 receipt，不读给模型的正文'
            return {'timeline':值.回执}

        def 呈现任务(树:str|None,任务表:list)->dict:
            '更新卡片'
            return {
                'card':'generic',
                'title':'更新时间线任务',
                'kind':'other',
                'rawInput':任务表,
            }

        @上下文.tools.登记(
            名称='timeline_tasks',
            描述=说明提供方,
            渲染=渲染,
            呈现元数据=元数据,
            呈现调用=呈现任务,
        )
        def 改任务(
            任务表:Annotated[list[任务补丁],线上键('tasks'),'非空的一批。新任务需要 id 和 title；更新需要 id 和有变化的字段。'],
            树:Annotated[str|None,线上键('tree'),'已有的树 ID。默认是当前选中的树。这次写入会选中该树。']=None,
            *,
            执行,
        )->任务输出:
            '整批原子写入。回执只覆盖这次改到的任务'
            if 执行.智能体 is None:
                raise 时间线错误('timeline_tasks 需要一个智能体会话')
            会话=执行.智能体.session
            if not 上下文.sessions.落盘(会话):
                raise 时间线持久化不可用('时间线需要耐久的会话存储')
            原始=[]
            for 项 in 任务表:
                补丁=dict(项)
                if 'weight' in 补丁:
                    补丁['timeShare']=补丁.pop('weight')
                原始.append(补丁)
            try:
                补丁表=[任务校验工具.校验补丁(项) for 项 in 原始]
            except 记录无效 as 错误:
                raise 时间线错误('tasks：'+str(错误)) from 错误
            指定=None
            if 树 is not None:
                try:
                    指定=任务校验工具.校验树标识(树)
                except 记录无效 as 错误:
                    raise 时间线错误('tree：'+str(错误)) from 错误
            盒子={}

            def 写下任务(状态:dict)->dict|None:
                '同一次调用重试返回已经记下的回执'
                for 调用 in 状态['calls']:
                    if 调用['id']==执行.调用号:
                        盒子['edited']=调用['tree']
                        盒子['receipt']=调用.get('receipt')
                        return None
                目标=指定 if 指定 is not None else 状态['view']['activeTreeId']
                树=None
                for 项 in 状态['view']['trees']:
                    if 项['id']==目标:
                        树=项
                        break
                if 树 is None:
                    if 指定 is None:
                        raise 时间线错误('先用 timeline_tree 开始一棵树')
                    raise 时间线错误('未知的任务树')
                盒子['edited']=树['id']
                时刻=当前毫秒()
                try:
                    任务表=任务图工具.补任务(树['tasks'],补丁表,时刻,配置.任务上限)
                except 记录无效 as 错误:
                    raise 时间线错误(str(错误)) from 错误
                回执=任务回执工具.生成回执(树,任务表,补丁表,时刻)
                盒子['receipt']=回执
                无历史=[]
                for 任务 in 任务表:
                    一条=任务.转字典()
                    一条['history']=[]
                    无历史.append(一条)
                下一树=dict(树)
                下一树['tasks']=无历史
                if 回执 is not None:
                    下一树['lastTaskUpdate']=时刻
                return {
                    'version':1,
                    'sessionId':会话.id,
                    'callId':执行.调用号,
                    'tree':下一树,
                    'receipt':回执,
                }

            存储.追加(会话,'plugin:timeline/tree',写下任务)
            视图=存储.状态于(会话)['view']
            当前树=None
            for 项 in 视图['trees']:
                if 项['id']==盒子.get('edited'):
                    当前树=项
                    break
            进度=None
            if 当前树 is not None:
                根=任务进度工具.度量全部(当前树['tasks']).获取(None)
                if 根 is not None:
                    进度=根.到摘要字典()
            return 任务输出(
                json.dumps({
                    'tree':盒子.get('edited'),
                    'progress':进度,
                    'priorities':任务优先级工具.优先任务(视图['trees']),
                },ensure_ascii=False),
                盒子.get('receipt'),
            )

        def 呈现拉取(树:str|None,条数:int|None)->dict:
            '读取类卡片'
            return {'card':'generic','title':'查看下一项工作','kind':'read'}

        @上下文.tools.登记(
            名称='timeline_pull',
            描述=('在结束当前目标之前查看还剩什么。按优先级返回 active '
                '或 pending 的叶子；若没有可执行的，则返回 blocked 的叶子。'
                'paused 的叶子会计数，但从不建议。'),
            渲染=渲染,
            呈现调用=呈现拉取,
        )
        def 拉取(
            树:Annotated[str|None,线上键('tree'),'当前目标的已有树；默认是选中的树。不会选中它。']=None,
            条数:Annotated[int|None,线上键('limit'),'建议数量上限。hasMore 表示同一类别里还有更多候选。']=None,
            *,
            执行,
        )->文本输出:
            '不改选中的树'
            if 执行.智能体 is None:
                raise 时间线错误('timeline_pull 需要一个智能体会话')
            视图=存储.状态于(执行.智能体.session)['view']
            if 树 is None:
                标识=视图['activeTreeId']
            else:
                try:
                    标识=任务校验工具.校验树标识(树)
                except 记录无效 as 错误:
                    raise 时间线错误('tree：'+str(错误)) from 错误
            树项=None
            for 项 in 视图['trees']:
                if 项['id']==标识:
                    树项=项
                    break
            if 树 is not None and 树项 is None:
                raise 时间线错误('未知的任务树')
            默认上限=min(12,配置.任务上限)
            限制=条数 if 条数 is not None else 默认上限
            if isinstance(限制,bool) or not isinstance(限制,int) or 限制<1 or 限制>配置.任务上限:
                raise 时间线错误('limit 必须是 1 到 '+str(配置.任务上限)+' 的整数')
            可读=None if 树项 is None else 可读视图工具.可读树(树项)
            叶子=[]
            if 可读 is not None:
                for 任务 in 可读['tasks']:
                    if 任务['kind']=='leaf' and 任务['status']!='retired':
                        叶子.append(任务)
            计数={'active':0,'pending':0,'blocked':0,'paused':0,'done':0}
            for 任务 in 叶子:
                计数[任务['status']]+=1
            工作=[任务 for 任务 in 叶子 if 任务['status'] in ('active','pending')]
            阻塞=[任务 for 任务 in 叶子 if 任务['status']=='blocked']
            候选=阻塞 if len(工作)==0 else 工作
            候选=sorted(候选,key=拉取工具.拉取顺序)
            if len(工作)>0:
                下一类='work'
            elif len(阻塞)>0:
                下一类='recheck-blocked'
            elif 计数['paused']>0:
                下一类='paused'
            elif len(叶子)>0:
                下一类='done'
            else:
                下一类='plan'
            树摘要=None
            if 可读 is not None:
                树摘要={'id':可读['id'],'title':可读['title'],'progress':可读['progress']}
            内容={
                'tree':树摘要,
                'next':下一类,
                'counts':计数,
                'tasks':[拉取工具.拉取行(任务) for 任务 in 候选[:限制]],
                'total':len(候选),
                'hasMore':len(候选)>限制,
            }
            if 视图['error'] is not None:
                内容['error']=视图['error']
            return 文本输出(json.dumps(内容,ensure_ascii=False))

        def 呈现阅读(树:str|None,任务:str|None,报告:str|None,讨论:str|None,
                 状态:str|None,条数:int|None)->dict:
            '读取类卡片'
            return {'card':'generic','title':'阅读时间线','kind':'read'}
            @上下文.tools.登记(
                名称='timeline_read',
                描述=('阅读选中的计划、它的讨论，以及最多三份最近的报告。'
                '按 task 筛选以看详情，或按 status 得到简短的叶子列表。'
                '单独使用 report 或 annotation，按 ID 阅读一份报告或一条讨论。'),
                渲染=渲染,
                呈现调用=呈现阅读,
            )
            def 读计划(
                树:Annotated[str|None,线上键('tree'),'可选的已有树 ID，只查看，不选中它。']=None,
                任务:Annotated[str|None,线上键('task'),'该树中的任务 ID。连同计划和报告概览返回它的详情、度量和讨论。']=None,
                报告:Annotated[str|None,线上键('report'),'查看一份已保存的报告及其讨论。']=None,
                讨论:Annotated[str|None,线上键('annotation'),'已保存的讨论或暂停/继续请求 ID；单独使用。']=None,
                状态:Annotated[str|None,线上键('status'),'叶子筛选；unfinished 包括 pending、active、paused 和 blocked。不能与 task 同时使用。']=None,
                条数:Annotated[int|None,线上键('limit'),'状态查询中的叶子上限，1 到 50。默认 12。单独使用时筛选未完成的叶子。']=None,
                *,
                执行,
            )->文本输出:
                '不写会话'
                if 执行.智能体 is None:
                    raise 时间线错误('timeline_read 需要一个智能体会话')
                视图=存储.状态于(执行.智能体.session)['view']
                参数={'tree':树,'task':任务,'report':报告,'annotation':讨论,'status':状态,'limit':条数}
                if 讨论 is not None or 报告 is not None:
                    return 文本输出(json.dumps(阅读工具.读一份(视图,参数),ensure_ascii=False))
                目标=树 if 树 is not None else 视图['activeTreeId']
                树项=None
                for 项 in 视图['trees']:
                    if 项['id']==目标:
                        树项=项
                        break
                if 树 is not None and 树项 is None:
                    raise 时间线错误('未知的任务树')
                可读=None if 树项 is None else 可读视图工具.可读树(树项)
                if 状态 is not None or 条数 is not None:
                    if 任务 is not None:
                        raise 时间线错误('task 和状态查询不能一起用')
                    return 文本输出(json.dumps(阅读工具.按状态(视图,树项,可读,参数),ensure_ascii=False))
                任务项=None
                if 任务 is not None:
                    if 可读 is not None:
                        for 项 in 可读['tasks']:
                            if 项['id']==任务:
                                任务项=项
                                break
                    if 任务项 is None:
                        raise 时间线错误('未知的任务')
                if 任务项 is None:
                    树值=可读
                else:
                    树值={'id':None if 树项 is None else 树项['id'],'title':None if 树项 is None else 树项['title'],'progress':None if 可读 is None else 可读['progress']}
                内容={
                    'tree':树值,
                    'trees':[{'id':项['id'],'title':项['title']} for 项 in 视图['trees']],
                    'reports':{
                        'total':len(视图['reports']),
                        'recent':[项.转字典() for 项 in 视图['reports'][-3:]],
                    },
                    'annotations':[项.转字典() for 项 in 阅读工具.相关讨论(视图,树项,任务)],
                    'error':视图['error'],
                }
                if 任务项 is not None:
                    内容['task']=任务项
                return 文本输出(编码(内容,ensure_ascii=False))

        读计划

        def 呈现回复(标识:str,文本:str)->dict:
            '回复卡片'
            return {'card':'generic','title':'回复时间线批注','kind':'other'}

        @上下文.tools.登记(
            名称='timeline_reply',
            描述=('处理完一条讨论后保存一条回复。对于暂停或继续，'
                '先在受影响的叶子上记下所要求的状态再确认，'
                '或回复阻碍原因。仅有回复不会改变任务状态。'),
            渲染=渲染,
            呈现调用=呈现回复,
        )
        def 回复(
            标识:Annotated[str,线上键('id'),'来自回复引用或 timeline_read 的讨论 ID。'],
            文本:Annotated[str,线上键('text'),'简短、自洽的结果或阻碍，通常 1 到 3 句，最多 4000 个字符。已保存的回复不能替换。'],
            *,
            执行,
        )->文本输出:
            '已保存的回复不能换成另一段文字'
            if 执行.智能体 is None:
                raise 时间线错误('timeline_reply 需要一个智能体会话')
            会话=执行.智能体.session
            if not 上下文.sessions.落盘(会话):
                raise 时间线持久化不可用('时间线需要耐久的会话存储')
            try:
                收标识=任务校验工具.校验笔记标识(标识)
                校验文本=字段要求工具.是去空白文本(1,4000)(文本)
            except 记录无效 as 错误:
                raise 时间线错误(str(错误)) from 错误

            def 写下回复(状态:dict)->dict|None:
                '同一段文字的重试不再写第二条'
                批注=None
                for 项 in 状态['view']['annotations']:
                    if 项.标识==收标识:
                        批注=项
                        break
                if 批注 is None:
                    raise 时间线错误('未知的用户讨论')
                if 批注.回复 is not None:
                    if 批注.回复.文本!=校验文本:
                        raise 时间线错误('已保存的讨论回复不能替换')
                    return None
                return {
                    'version':1,
                    'sessionId':会话.id,
                    'id':收标识,
                    'text':校验文本,
                    'createdAt':当前毫秒(),
                }

            存储.追加(会话,'plugin:timeline/reply',写下回复)
            批注=None
            for 项 in 存储.状态于(会话)['view']['annotations']:
                if 项.标识==收标识:
                    批注=项
                    break
            内容={'annotation':收标识}
            if 批注 is None or 批注.控制 is None:
                内容['resolved']=True
            else:
                结局=批注.控制.结局
                内容['replied']=True
                内容['planState']='unconfirmed' if 结局 is None else 结局.状态
            return 文本输出(json.dumps(内容,ensure_ascii=False))

        return (
            任务树,
            改任务,
            拉取,
            读计划,
            回复,
        )
