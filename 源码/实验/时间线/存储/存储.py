'时间线的写入口。同一会话的变更串行刷盘。连接服务上的 RPC 不在这里重建'
import hashlib,json,threading
from ....依赖.cordis import 服务
from ....内核.会话 import 追加插件记录
from ....基础设施.通用工具 import 当前毫秒,毫秒转UTC的ISO文本带Z
from ....模型后端.llm import 创建用户消息
from ..异常 import 时间线错误,时间线持久化不可用,记录无效
from ..记录.记录 import 新建标识,同样,检查点字节
from ..记录.校验任务 import 校验树标识
from ..记录.校验记录 import 校验请求记录
from ..记录.协议 import 校验编辑请求,校验浏览器语言
from ..策略.策略 import 批注上限
from ..任务.检查点 import 检查点
from ..任务.进度 import 度量全部
from ..任务.优先级 import 有效优先级
from ..协作.控制 import 待定控制
from .投影.投影 import 折叠记录

__all__=['时间线存储']

编码=json.dumps
解码=json.loads
摘要=hashlib.sha256


def _任务上下文(状态,目标,已有):
    '讨论上下文带上进度，方便模型不用再读一遍树'
    #先在视图里找到树；任务目标再对上那一条，退出的只在已有讨论上放行
    树=None
    for 项 in 状态['view']['trees']:
        if 项['id']==目标['tree']:
            树=项
            break
    任务=None
    if 目标['kind']=='task' and 树 is not None:
        for 项 in 树['tasks']:
            if 项['id']==目标['task']:
                任务=项
                break
    if 树 is None or (
        目标['kind']=='task' and (任务 is None or (任务['status']=='retired' and 已有 is None))
    ):
        raise 时间线错误('未知的可用时间线任务')
    #有任务才带上度量出来的进度
    进度=None
    if 任务 is not None:
        度量=度量全部(树['tasks']).get(任务['id'])
        if 度量 is not None:
            进度={'progress':度量['progress'],'status':度量['status']}
    return {
        'kind':目标['kind'],
        'tree':树['id'],
        'treeTitle':树['title'],
        'task':None if 任务 is None else 任务['id'],
        'taskTitle':None if 任务 is None else 任务['title'],
        'status':None if 任务 is None else 任务['status'],
        'progress':进度,
        'description':树['description'] if 任务 is None else 任务['description'],
        'note':'' if 任务 is None else 任务['note'],
        'priority':None if 任务 is None else 任务['priority'],
        'details':'' if 任务 is None else 任务['details'],
    }


def _紧急优先级(先前,下一,变更):
    '进入或离开 P0 才立刻通知。模型改任务不发这个事件'
    之前=None
    之后=None
    for 树 in 先前['view']['trees']:
        if 树['id']==变更['treeId']:
            之前=树
            break
    for 树 in 下一['view']['trees']:
        if 树['id']==变更['treeId']:
            之后=树
            break
    if 之前 is None or 之后 is None:
        raise 时间线错误('已接受的优先级记录只能更新已有的树')
    if 变更['priority']=='P0':
        return True
    for 任务 in 之前['tasks']:
        if 任务['id']==变更['taskId'] and 任务['priority']=='P0':
            return True
    旧=有效优先级(之前['tasks']).get(变更['taskId'])=='P0'
    新=有效优先级(之后['tasks']).get(变更['taskId'])=='P0'
    return 旧!=新


class 时间线存储(服务):
    '经活会话写入时间线。模型工具的操作比用户编辑窄'
    def __init__(自身,上下文,读取,配置,设置语言):
        '登记 timeline。卸下之后拒绝新的写入，正在写的那次仍写完'
        super().__init__(上下文,'timeline')
        自身.读取=读取
        自身.配置=配置
        自身.设置语言=设置语言
        自身.已关闭=False
        自身.待写锁=threading.Lock()
        自身.会话锁={}
        自身.未刷=set()
        自身.紧急=set()

        def 排空():
            '卸下后不再接受新写入'
            def 拆除():
                '只翻标记。当前持锁的那次写入自己结束'
                自身.已关闭=True
            return 拆除

        上下文.副作用(排空,'timeline: pending session writes')

    def 设置界面语言(自身,语言):
        '界面直接把解析好的语言交给宿主，不经过浏览器通道'
        自身.设置语言(校验浏览器语言(语言))

    def 可用(自身,会话):
        '活着、还在会话表里、并且有持久化后端，才能写新记录'
        if 自身.已关闭:
            return False
        if 自身.ctx.sessions.获取(会话.id) is not 会话:
            return False
        return 自身.ctx.获取服务('sessionPersistence',False) is not None

    def 状态于(自身,会话):
        '从会话投影读任务、报告和活动'
        return 自身.读取(会话)

    def 编辑(自身,输入):
        '只有用户能写讨论和优先级。导入和移除走维护阶段'
        #请求先校验；会话没开就试着恢复，仍没有就失败
        try:
            请求=校验编辑请求(输入)
        except 记录无效 as 错误:
            raise 时间线错误(str(错误)) from 错误
        标识=请求['sessionId']
        智能体=自身.ctx.agents.获取(标识)
        if 智能体 is None:
            控制器=自身.ctx.获取服务('sessionController',False)
            if 控制器 is None:
                raise 时间线错误('编辑时间线之前先打开这个会话')
            恢复=控制器.resolveAgent(标识)
            if isinstance(恢复,dict) and 'error' in 恢复:
                raise 恢复['error']
            if isinstance(恢复,dict) and 'agent' in 恢复:
                智能体=恢复['agent']
            else:
                智能体=恢复
        if 智能体 is None:
            raise 时间线错误('编辑时间线之前先打开这个会话')
        #导入和移除进维护；送达只改还在发送的请求
        会话=智能体.session
        if not 自身.ctx.sessions.落盘(会话):
            raise 时间线持久化不可用('时间线需要耐久的会话存储')
        if 请求['action']=='import' or 请求['action']=='remove':
            return 自身._维护转移(智能体,请求)
        if 请求['action']=='delivery':
            def 改送达(状态):
                '还在发送中的请求才改送达'
                批注=None
                for 项 in 状态['view']['annotations']:
                    if 项['id']==请求['id']:
                        批注=项
                        break
                if 批注 is None or 'control' not in 批注:
                    raise 时间线错误('未知的时间线控制请求')
                if 批注['control']['delivery']!='sending':
                    return None
                return {
                    'version':1,
                    'sessionId':会话.id,
                    'id':请求['id'],
                    'delivery':请求['delivery'],
                }
            自身.追加(会话,'plugin:timeline/delivery',改送达)
            return {'action':'delivery'}
        #控制单独走；优先级没变化就不写；其余是讨论
        if 请求['action']=='control':
            return 自身._控制(会话,请求)
        if 请求['action']=='priority':
            def 改优先级(状态):
                '已退出的任务不能改优先级。没变化就不写'
                树=None
                for 项 in 状态['view']['trees']:
                    if 项['id']==请求['tree']:
                        树=项
                        break
                任务=None
                if 树 is not None:
                    for 项 in 树['tasks']:
                        if 项['id']==请求['task']:
                            任务=项
                            break
                if 树 is None or 任务 is None or 任务['status']=='retired':
                    raise 时间线错误('未知的可用时间线任务')
                if 任务['priority']==请求['priority']:
                    return None
                return {
                    'version':1,
                    'sessionId':会话.id,
                    'treeId':请求['tree'],
                    'taskId':任务['id'],
                    'priority':请求['priority'],
                    'createdAt':当前毫秒(),
                }
            自身.追加(会话,'plugin:timeline/priority',改优先级)
            return {'action':'priority'}
        return 自身._讨论(会话,请求)

    def _维护转移(自身,智能体,请求):
        '导入和移除在空闲维护里做。保存之后再通知智能体'
        def 任务():
            '维护阶段里完成转移'
            return 自身._转移(智能体,请求)
        结果,通知=智能体.执行维护(任务)
        if 通知 is not None:
            try:
                智能体.后续(通知)
                if 请求['action']=='import' and not 自身.ctx.sessions.落盘(智能体.session):
                    raise 时间线持久化不可用('时间线续作需要耐久的会话存储')
                结果=dict(结果)
                结果['notified']=True
            except Exception as 错误:
                自身.ctx.日志.警告('时间线的树已经保存，但通知失败了：'+str(错误))
        return 结果

    def _转移(自身,智能体,请求):
        '导入换新的树标识。移除进行中的会话时给智能体留一条说明'
        #导入按检查点摘要或复制标识分配树
        会话=智能体.session
        通知=None
        if 请求['action']=='import':
            点=检查点.从文本(请求['content'])
            摘要值=摘要(编码(点.到值(),ensure_ascii=False,sort_keys=True).encode('utf-8')).hexdigest()
            if 请求['copy']:
                源=摘要(请求['id'].encode('utf-8')).hexdigest()
            else:
                源=摘要值
            标识=校验树标识(新建标识('tree',源))
            盒子={'reused':False}

            def 预备(状态):
                '同一导入标识不能拿去导入另一份检查点'
                #这次调用已经落过盘：树还在就复用，树被删了就拒绝再导
                先前调用=None
                for 调用 in 状态['calls']:
                    if 调用['id']==请求['id']:
                        先前调用=调用
                        break
                if 先前调用 is not None:
                    if 先前调用['tree']!=标识:
                        raise 时间线错误('这个导入标识已经用于另一份检查点')
                    还在=any(树['id']==标识 for 树 in 状态['view']['trees'])
                    if not 还在:
                        raise 时间线错误('这次导入已经被移除。要恢复请重新开始一次导入。')
                    盒子['reused']=True
                    return None
                #预备还按着同一标识时直接复用
                已备=状态['preparedImport']
                if 已备 is not None and 已备['callId']==请求['id']:
                    if 已备['tree']['id']!=标识:
                        raise 时间线错误('这个导入标识已经用于另一份检查点')
                    盒子['reused']=True
                    return None
                #新树受树数和任务数上限；要继续时把续作正文放进记录
                已有=None
                for 树 in 状态['view']['trees']:
                    if 树['id']==标识:
                        已有=树
                        break
                if 已有 is None and len(状态['view']['trees'])>=自身.配置.树上限:
                    raise 时间线错误('最多 '+str(自身.配置.树上限)+' 棵任务树，请先移除不用的')
                if len(点.任务表)>自身.配置.任务上限:
                    raise 时间线错误('每棵树最多 '+str(自身.配置.任务上限)+' 条任务')
                恢复=点.恢复(标识,当前毫秒())
                树=恢复['tree'] if 已有 is None else 已有
                盒子['reused']=已有 is not None
                续作文本=(
                    'Continue task tree '+编码(树['title'])+' ('+树['id']+') '
                    'from its saved progress. Tasks active at the checkpoint: '
                    +(','.join(恢复['resume']) if len(恢复['resume'])>0 else 'none')
                    +'. Preserve other user pauses and recheck blockers.'
                )
                续作=None
                if 请求['continue']:
                    续作=创建用户消息({
                        'source':{'kind':'user'},
                        'content':[{'type':'text','text':续作文本}],
                    })
                记录={
                    'version':1,
                    'sessionId':会话.id,
                    'callId':请求['id'],
                    'tree':树,
                    'annotations':[] if 已有 is not None else 恢复['annotations'],
                    'prepared':True,
                }
                if 续作 is not None:
                    记录['continuation']={'id':续作['id'],'text':续作文本}
                return 记录

            自身.追加(会话,'plugin:timeline/import',预备)

            #预备还在才公布；继续请求再看收件箱里还在不在
            def 就绪(状态):
                '预备还在才公布'
                if 状态['preparedImport'] is None or 状态['preparedImport']['callId']!=请求['id']:
                    return None
                return {'version':1,'sessionId':会话.id,'callId':请求['id']}

            自身.追加(会话,'plugin:timeline/import-ready',就绪)
            状态=自身.状态于(会话)
            调用=None
            for 项 in 状态['calls']:
                if 项['id']==请求['id']:
                    调用=项
                    break
            树=None
            for 项 in 状态['view']['trees']:
                if 项['id']==标识:
                    树=项
                    break
            if 调用 is None or 树 is None:
                raise 时间线错误('时间线导入没有公布')
            已通知=False
            if 请求['continue'] and 调用.get('continuation') is not None:
                续作=调用['continuation']
                if 调用.get('notified'):
                    还在队列=False
                    for 消息 in 智能体.inbox.下一轮队列:
                        if 消息['id']==续作['id']:
                            还在队列=True
                            break
                    已通知=not 还在队列
                else:
                    通知={
                        'id':续作['id'],
                        'role':'user',
                        'source':{'kind':'user'},
                        'content':[{'type':'text','text':续作['text']}],
                    }
            结果={
                'action':'import',
                'tree':标识,
                'reused':盒子['reused'],
                'notified':已通知,
            }
            return 结果,通知
        #已经开过轮次就不能当草稿移除，并给智能体留一句说明
        盒子={'removed':False,'draft':False}

        def 移除(状态):
            '已经开过轮次的会话不能用草稿移除'
            if 请求.get('draft') is True and 状态['hasTurn']:
                raise 时间线错误('这个会话已经开始。请从菜单里移除任务树。')
            树=None
            for 项 in 状态['view']['trees']:
                if 项['id']==请求['tree']:
                    树=项
                    break
            if 树 is None:
                return None
            盒子['removed']=True
            盒子['draft']=not 状态['hasTurn']
            if not 盒子['draft']:
                盒子['notice']=创建用户消息({
                    'source':{'kind':'user'},
                    'content':[{
                        'type':'text',
                        'text':(
                            'User removed task tree '+编码(树['title'])+' ('
                            +树['id']+') from this session. Leave it removed '
                            'unless the user requests it again.'
                        ),
                    }],
                })
            return {'version':1,'sessionId':会话.id,'treeId':树['id']}

        自身.追加(会话,'plugin:timeline/remove',移除)
        结果={
            'action':'remove',
            'removed':盒子['removed'],
            'notified':False,
            'draft':盒子['draft'],
        }
        return 结果,盒子.get('notice')

    def _控制(自身,会话,请求):
        '先保存再决定要不要派发。超时只允许用户再请求一次'
        盒子={}

        def 写下(状态):
            '同一标识不能改成另一份内容'
            #同一标识已经在，意图、正文和目标必须和这次完全一样
            已有=None
            for 项 in 状态['view']['annotations']:
                if 项['id']==请求['id']:
                    已有=项
                    break
            if 已有 is not None:
                同样意图=已有.get('control',{}).get('action')==请求['intent']
                同样文本=已有['text']==请求['text']
                同样目标=同样(已有['target'],请求['target'])
                if not (同样意图 and 同样文本 and 同样目标):
                    raise 时间线错误('请求标识不能复用到不同的内容')
            #确认窗口里还有重叠请求就不再写一条
            保存=已有
            if 保存 is None:
                保存=待定控制(
                    状态['view']['annotations'],请求['target'],
                    状态['view']['trees'],当前毫秒())
            if 保存 is not None:
                盒子['saved']=保存
                盒子['context']={'target':保存['target']}
                盒子['dispatch']=False
                return None
            #树或未退出的任务必须还在，新请求先记成发送中
            目标=请求['target']
            树=None
            for 项 in 状态['view']['trees']:
                if 项['id']==目标['tree']:
                    树=项
                    break
            任务=None
            if 目标['kind']=='task' and 树 is not None:
                for 项 in 树['tasks']:
                    if 项['id']==目标['task']:
                        任务=项
                        break
            if 树 is None or (目标['kind']=='task' and (任务 is None or 任务['status']=='retired')):
                raise 时间线错误('未知的可用时间线任务')
            保存={
                'id':请求['id'],
                'target':目标,
                'text':请求['text'],
                'createdAt':当前毫秒(),
                'reply':None,
                'control':{'action':请求['intent'],'delivery':'sending','outcome':None},
            }
            盒子['saved']=保存
            盒子['dispatch']=True
            盒子['context']={
                'target':目标,
                'treeTitle':树['title'],
                'taskTitle':None if 任务 is None else 任务['title'],
            }
            return {'version':1,'sessionId':会话.id,'annotation':保存}

        自身.追加(会话,'plugin:timeline/annotation',写下)
        if 'saved' not in 盒子:
            raise 时间线错误('时间线请求没有保存')
        当前=None
        for 项 in 自身.状态于(会话)['view']['annotations']:
            if 项['id']==盒子['saved']['id']:
                当前=项
                break
        批注=盒子['saved'] if 当前 is None else 当前
        结局空=True
        if 'control' in 批注 and 批注['control']['outcome'] is not None:
            结局空=False
        return {
            'action':'control',
            'annotation':批注,
            'dispatch':盒子['dispatch'] and 结局空,
            'context':盒子['context'],
        }

    def _讨论(自身,会话,请求):
        '保存讨论，并带回模型回复时要用的上下文'
        盒子={}

        def 写下(状态):
            '同一标识不能改成另一份内容。已存在且相同则不重复写'
            #同一标识已在时，正文和目标必须相同，而且不能是控制
            已有=None
            for 项 in 状态['view']['annotations']:
                if 项['id']==请求['id']:
                    已有=项
                    break
            if 已有 is not None and (
                'control' in 已有 or 已有['text']!=请求['text']
                or not 同样(已有['target'],请求['target'])
            ):
                raise 时间线错误('讨论标识不能复用到不同的内容')
            #报告目标带区间摘要；树和任务走任务上下文
            目标=请求['target']
            if 目标['kind']=='report':
                报告=None
                for 项 in 状态['view']['reports']:
                    if 项['id']==目标['report']:
                        报告=项
                        break
                if 报告 is None:
                    raise 时间线错误('未知的时间线报告')
                盒子['context']={
                    'kind':'report',
                    'report':报告['id'],
                    'start':毫秒转UTC的ISO文本带Z(报告['start']),
                    'end':毫秒转UTC的ISO文本带Z(报告['end']),
                    'level':报告['level'],
                    'summary':报告['summary'],
                }
            else:
                盒子['context']=_任务上下文(状态,目标,已有)
            #新讨论才落盘，相同的旧讨论不再写一条
            if 已有 is None:
                保存={
                    'id':请求['id'],
                    'target':请求['target'],
                    'text':请求['text'],
                    'createdAt':当前毫秒(),
                    'reply':None,
                }
            else:
                保存=已有
            盒子['saved']=保存
            if 已有 is None:
                return {'version':1,'sessionId':会话.id,'annotation':保存}
            return None

        自身.追加(会话,'plugin:timeline/annotation',写下)
        if 'saved' not in 盒子 or 'context' not in 盒子:
            raise 时间线错误('时间线讨论没有保存')
        return {
            'action':'annotate',
            'annotation':盒子['saved'],
            'context':盒子['context'],
        }

    def 追加(自身,会话,类型,变更):
        '串行改一个活会话，并把追加日志刷下去'
        锁=自身._会话锁(会话.id)
        with 锁:
            if not 自身.可用(会话):
                raise 时间线持久化不可用('时间线需要一个活着的、有耐久存储的会话')
            先前=自身.状态于(会话)
            if callable(变更):
                数据=变更(先前)
            else:
                数据=变更
            if 数据 is not None:
                自身._写下(会话,类型,数据,先前)
            if 会话.id not in 自身.未刷 and 会话.id not in 自身.紧急:
                return
            要紧急=会话.id in 自身.紧急
            try:
                if not 自身.ctx.sessions.落盘(会话):
                    raise 时间线持久化不可用('没有会话持久化监听')
            except 时间线错误:
                raise
            except Exception as 错误:
                raise 时间线持久化不可用('时间线没能保存会话。请检查存储后再试。') from 错误
            自身.未刷.discard(会话.id)
            if 要紧急:
                自身.紧急.discard(会话.id)
                自身.ctx.广播('timeline/priority',会话)

    def _写下(自身,会话,类型,数据,先前):
        '先确认折完之后状态真的变了，再追加插件记录'
        if 数据['sessionId']!=会话.id:
            raise 时间线错误('时间线更新属于另一个会话')
        批注数=len(先前['view']['annotations'])
        if 类型=='plugin:timeline/annotation' and 批注数>=批注上限:
            raise 时间线错误('每个会话最多 '+str(批注上限)+' 条讨论')
        if 类型=='plugin:timeline/import' and 'annotations' in 数据:
            if 批注数+len(数据['annotations'])>批注上限:
                raise 时间线错误('每个会话最多 '+str(批注上限)+' 条讨论')
        序列=编码(数据,ensure_ascii=False)
        if 类型=='plugin:timeline/tree' and len(序列.encode('utf-8'))>检查点字节:
            raise 时间线错误('任务树更新最多保存 2 MiB。请缩短详情，或把工作拆到别的树。')
        解码值=解码(序列)
        #请求记录只是记下调用，不折进状态；其余类型都先折一遍看语义变没变
        if 类型=='plugin:timeline/request':
            try:
                校验请求记录(解码值)
            except 记录无效 as 错误:
                raise 时间线错误(str(错误)) from 错误
            下一=先前
        else:
            下一=折叠记录(先前,{'type':类型,'data':解码值})
            if 下一 is 先前:
                raise 时间线错误('无效的时间线更新')
        紧急=会话.id in 自身.紧急 or (
            'priority' in 数据 and _紧急优先级(先前,下一,数据))
        追加插件记录(会话,类型,解码值)
        自身.未刷.add(会话.id)
        if 紧急:
            自身.紧急.add(会话.id)

    def _会话锁(自身,标识):
        '每个会话一把锁，不同会话可以同时写'
        with 自身.待写锁:
            if 自身.已关闭:
                raise 时间线持久化不可用('时间线存储已关闭')
            if 标识 not in 自身.会话锁:
                自身.会话锁[标识]=threading.Lock()
            return 自身.会话锁[标识]
