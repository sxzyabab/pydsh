'把窗口里的步骤收成轮次行'
from .合计 import 会话合计
from .折叠 import 调用上限,工具区间并
from .折叠文本 import 是代码模式
from .用量 import 是数

__all__=['汇总轮次','回合上下文','汇总合计']

空图=()


def 触发档(来源):
    '人写的提问高于自动上下文。同档保留先到的那条'
    if 来源=='user':
        return 4
    if 来源=='team-message':
        return 3
    if 来源 in ('agent-message','subagent-settled'):
        return 2
    if 来源 in ('goal','schedule','webhook','tool-jobs','cordis-host-runner'):
        return 1
    return 0


def 最后上下文(步骤列):
    '这一轮最后一次量到的上下文。没用量的步沿用前值'
    上下文=None
    for 步骤 in 步骤列:
        if 是数(步骤.get('context')):
            上下文=步骤['context']
    return 上下文


def 轮次缓存(步骤列):
    '报了读和提示词的步骤，按词数加权'
    读=0
    写=0
    上下文=0
    量过=False
    for 步骤 in 步骤列:
        if not 是数(步骤.get('cacheRead')) or not 是数(步骤.get('context')):
            continue
        读=读+步骤['cacheRead']
        写=写+(步骤.get('cacheWrite') or 0)
        上下文=上下文+步骤['context']
        量过=True
    比例=min(1,读/上下文) if 量过 and 上下文>0 else None
    return {
        'rate':比例,
        'read':读 if 量过 else None,
        'write':写 if 量过 else None,
        'context':上下文 if 量过 else None,
    }


def 点名调用(调用列):
    '按次数从高到低。次数相同保留调用顺序'
    次数={}
    顺序=[]
    for 调用 in 调用列:
        工具名=调用.get('name')
        if 工具名 is None:
            continue
        if 工具名 not in 次数:
            顺序.append(工具名)
            次数[工具名]=0
        次数[工具名]=次数[工具名]+1
    列=[{'name':工具名,'count':次数[工具名]} for 工具名 in 顺序]
    列.sort(key=lambda 条目:条目['count'],reverse=True)
    return 列


def 并入内层(步骤,内层):
    '代码模式派发并回这一步。运行器本身让位给真正的工具'
    if len(内层)==0:
        return 步骤
    内层调用=[]
    for 份 in 内层:
        内层调用.extend(份.get('calls') or [])
    调用=[条目 for 条目 in 步骤.get('calls') or [] if not 是代码模式(条目.get('name'))]
    调用.extend(内层调用)
    调用.sort(key=lambda 条目:条目.get('seq') or 0)
    调用=调用[:调用上限]
    字符=0
    错误=0
    for 调用项 in 调用:
        字符=字符+(调用项.get('chars') or 0)
    for 调用项 in 内层调用:
        if 调用项.get('error') is True:
            错误=错误+1
    出=dict(步骤)
    出['calls']=调用
    出['tools']=点名调用(调用)
    出['toolOutput']=字符
    出['toolWall']=工具区间并(调用)
    出['toolErrors']=(步骤.get('toolErrors') or 0)+错误
    return 出


def 汇总一轮(回合,步骤列):
    '一轮的步骤收成表上的那一行'
    首词和=0
    首词未知=0
    模型和=0
    模型未知=0
    解码和=0
    解码未知=0
    输出和=0
    输出未知=0
    工具和=0
    可配对=0
    工具未完=0
    工具墙=0
    量过墙=False
    工具次={}
    工具序=[]
    #把各步的工具次数，以及能相加的时长和词数加总
    for 步骤 in 步骤列:
        for 条目 in 步骤.get('tools') or []:
            工具名=条目.get('name')
            if 工具名 not in 工具次:
                工具序.append(工具名)
                工具次[工具名]=0
            工具次[工具名]=工具次[工具名]+(条目.get('count') or 0)
        if 是数(步骤.get('ttft')):
            首词和=首词和+步骤['ttft']
        else:
            首词未知=首词未知+1
        if 是数(步骤.get('model')):
            模型和=模型和+步骤['model']
        else:
            模型未知=模型未知+1
        if 是数(步骤.get('decode')):
            解码和=解码和+步骤['decode']
        else:
            解码未知=解码未知+1
        if 是数(步骤.get('output')):
            输出和=输出和+步骤['output']
        else:
            输出未知=输出未知+1
        if 是数(步骤.get('tool')):
            工具和=工具和+步骤['tool']
            可配对=可配对+1
        if 是数(步骤.get('toolWall')):
            工具墙=工具墙+步骤['toolWall']
            量过墙=True
        工具未完=工具未完+(步骤.get('toolPending') or 0)
    全部=len(步骤列)
    首=步骤列[0] if 全部>0 else None
    尾=步骤列[-1] if 全部>0 else None
    #墙钟用首步开始到末步结束；还在跑就没有
    墙=None
    if 首 is not None and 尾 is not None and 尾.get('running') is not True and 是数(首.get('startTime')) and 是数(尾.get('endTime')):
        墙=max(0,尾['endTime']-首['startTime'])
    #回答、重试、工具错误和输出从各步里收集
    回答=None
    重试=0
    工具错=0
    工具输出=0
    末步墙=None
    for 步骤 in 步骤列:
        if 步骤.get('answer') is not None:
            回答=步骤['answer']
        重试=重试+(步骤.get('retries') or 0)
        工具错=工具错+(步骤.get('toolErrors') or 0)
        if 是数(步骤.get('toolOutput')):
            工具输出=工具输出+步骤['toolOutput']
        if 是数(步骤.get('wall')):
            末步墙=步骤['wall']
    缓存=轮次缓存(步骤列)
    工具列=[{'name':工具名,'count':工具次[工具名]} for 工具名 in 工具序]
    工具列.sort(key=lambda 条目:条目['count'],reverse=True)
    return {
        'turn':回合,
        'steps':步骤列,
        'startTime':首.get('startTime') if 首 is not None and 是数(首.get('startTime')) else None,
        'context':最后上下文(步骤列),
        'ttft':None if 首词未知==全部 else 首词和,
        'ttftPending':0 if 首词未知==全部 else 首词未知,
        'model':None if 模型未知==全部 else 模型和,
        'modelPending':模型未知,
        'decode':None if 解码未知==全部 else 解码和,
        'tps':输出和/(解码和/1000) if 解码和>0 and 输出和>0 else None,
        'output':None if 输出未知==全部 else 输出和,
        'tool':None if 可配对==0 else 工具和,
        'toolWall':工具墙 if 量过墙 else None,
        'toolPending':0 if 可配对==0 else 工具未完,
        'tools':工具列,
        'cacheHit':缓存['rate'],
        'cacheRead':缓存['read'],
        'cacheWrite':缓存['write'],
        'cacheContext':缓存['context'],
        'retries':重试,
        'toolErrors':工具错,
        'toolOutput':工具输出,
        'lastStepWall':末步墙,
        'running':尾 is not None and 尾.get('running') is True,
        'interrupted':any(步骤.get('interrupted') is True for 步骤 in 步骤列),
        'aborted':any(步骤.get('aborted') is True for 步骤 in 步骤列),
        'wall':墙,
        'compactions':[],
        'events':[],
        'prompt':None,
        'promptImages':空图,
        'promptSource':None,
        'promptSender':None,
        'answer':回答,
    }


def 是空步(步骤):
    '什么都没量到。中断时追加的空尾巴就是这样'
    return 步骤.get('context') is None and 步骤.get('ttft') is None and 步骤.get('model') is None and 步骤.get('tool') is None and (步骤.get('toolPending') or 0)==0 and len(步骤.get('tools') or [])==0 and (步骤.get('wall') is None or 步骤.get('wall')==0)


def 汇总轮次(节点列):
    '已发布节点按轮次归并。代码模式按根调用并回那一步'
    分组={}
    结束于={}
    结束种类={}
    提问={}
    内层={}
    压缩={}
    事件={}
    #按种类把节点分进轮次、提问、结束、内层、压缩和事件
    for 节点 in 节点列:
        数据=节点.get('data') or {}
        种类=数据.get('kind')
        if 种类=='prompt':
            先前=提问.get(数据.get('turn'))
            档=触发档(数据.get('source'))
            正文=数据.get('prompt') or ''
            if 先前 is None or 档>触发档(先前['source']) or (档==触发档(先前['source']) and 先前['text']=='' and 正文!=''):
                提问[数据.get('turn')]={
                    'text':正文,
                    'images':数据.get('images') or 空图,
                    'source':数据.get('source'),
                    'sender':数据.get('sender'),
                }
            continue
        if 种类=='end':
            if 是数(数据.get('endTime')):
                结束于[数据.get('turn')]=数据['endTime']
            if 数据.get('closeKind') is not None:
                结束种类[数据.get('turn')]=数据['closeKind']
            continue
        if 种类=='event':
            指标=数据.get('metrics') or {}
            if not 是数(指标.get('turn')):
                continue
            事件.setdefault(指标['turn'],[]).append(指标)
            continue
        if 种类=='compaction':
            指标=数据.get('metrics') or {}
            if not 是数(指标.get('turn')):
                continue
            压缩.setdefault(指标['turn'],[]).append(指标)
            continue
        if 种类=='inner':
            内层键=str(数据.get('turn'))+':'+str(数据.get('step'))
            内层.setdefault(内层键,[]).append(数据)
            continue
        指标=数据.get('metrics') or {}
        if not 是数(指标.get('turn')):
            continue
        分组.setdefault(指标['turn'],[]).append(指标)
    轮次=[]
    顺序=sorted(分组.keys())
    序=0
    #没有边界的桶丢掉；收尾未完成的步，再并上内层调用和提问
    for 回合 in 顺序:
        桶=分组.get(回合)
        if 桶 is None:
            序=序+1
            continue
        步骤列表=sorted(桶,key=lambda 条目:条目.get('step') or 0)
        有界=回合 in 提问 or 回合 in 结束于 or any(步骤.get('startTime') is not None or 步骤.get('mark')=='end' for 步骤 in 步骤列表)
        if not 有界:
            序=序+1
            continue
        下标=0
        while 下标<len(步骤列表)-1:
            当前步=步骤列表[下标]
            if 当前步.get('running') is True:
                改=dict(当前步)
                改['running']=False
                步骤列表[下标]=改
            下标=下标+1
        结束时刻=结束于.get(回合)
        if 结束时刻 is not None and len(步骤列表)>1 and 是空步(步骤列表[-1]):
            步骤列表.pop()
        if len(步骤列表)>0:
            最后=步骤列表[-1]
            if 结束时刻 is not None and 最后.get('endTime') is None:
                改=dict(最后)
                改['endTime']=结束时刻
                改['wall']=max(0,结束时刻-最后['startTime']) if 是数(最后.get('startTime')) else None
                改['running']=False
                改['aborted']=True
                步骤列表[-1]=改
        合并=[并入内层(步骤,内层.get(str(回合)+':'+str(步骤.get('step'))) or []) for 步骤 in 步骤列表]
        合计=汇总一轮(回合,合并)
        提问记录=提问.get(回合)
        合计['compactions']=sorted(压缩.get(回合) or [],key=lambda 条目:条目.get('startTime') or 0)
        合计['events']=sorted(事件.get(回合) or [],key=lambda 条目:条目.get('time') or 0)
        if 序<len(顺序)-1 or 结束时刻 is not None:
            合计['running']=False
        if 结束种类.get(回合)=='interrupted':
            合计['interrupted']=True
        合计['prompt']=None if 提问记录 is None or 提问记录['text']=='' else 提问记录['text']
        合计['promptImages']=空图 if 提问记录 is None else 提问记录['images']
        合计['promptSource']=None if 提问记录 is None else 提问记录['source']
        合计['promptSender']=None if 提问记录 is None else 提问记录['sender']
        轮次.append(合计)
        序=序+1
    return 轮次


def 回合上下文(回合,口径):
    '最新取最后一步，累计把各步提示词加起来'
    if 口径=='latest':
        return 回合.get('context')
    和=0
    量过=False
    for 步骤 in 回合.get('steps') or []:
        if not 是数(步骤.get('context')):
            continue
        和=和+步骤['context']
        量过=True
    return 和 if 量过 else None


def 汇总合计(轮次列):
    '已加载窗口的合计。上下文档始终是各步累计'
    步数=0
    输出和=0
    输出量过=False
    读=0
    写=0
    上下文和=0
    缓存量过=False
    首词和=0
    首词量过=False
    首词未完=0
    模型和=0
    模型量过=False
    模型未完=0
    解码和=0
    工具和=0
    工具量过=False
    工具未完=0
    工具墙=0
    墙量过=False
    总和=0
    总量过=False
    #各轮能加的量分别累加，没量到的不进合计
    for 回合 in 轮次列:
        步数=步数+len(回合.get('steps') or [])
        if 是数(回合.get('output')):
            输出和=输出和+回合['output']
            输出量过=True
        if 是数(回合.get('cacheRead')) and 是数(回合.get('cacheContext')):
            读=读+回合['cacheRead']
            写=写+(回合.get('cacheWrite') or 0)
            上下文和=上下文和+回合['cacheContext']
            缓存量过=True
        if 是数(回合.get('ttft')):
            首词和=首词和+回合['ttft']
            首词量过=True
        首词未完=首词未完+(回合.get('ttftPending') or 0)
        if 是数(回合.get('model')):
            模型和=模型和+回合['model']
            模型量过=True
        模型未完=模型未完+(回合.get('modelPending') or 0)
        if 是数(回合.get('decode')):
            解码和=解码和+回合['decode']
        if 是数(回合.get('tool')):
            工具和=工具和+回合['tool']
            工具量过=True
        工具未完=工具未完+(回合.get('toolPending') or 0)
        if 是数(回合.get('toolWall')):
            工具墙=工具墙+回合['toolWall']
            墙量过=True
        if 是数(回合.get('wall')):
            总和=总和+回合['wall']
            总量过=True
    #上下文档按步累计，不看轮次上的口径
    累计=0
    累计量过=False
    for 回合 in 轮次列:
        for 步骤 in 回合.get('steps') or []:
            if not 是数(步骤.get('context')):
                continue
            累计=累计+步骤['context']
            累计量过=True
    return 会话合计(
        len(轮次列),步数,
        累计 if 累计量过 else None,
        输出和 if 输出量过 else None,
        min(1,读/上下文和) if 缓存量过 and 上下文和>0 else None,
        读 if 缓存量过 else None,
        写 if 缓存量过 else None,
        上下文和 if 缓存量过 else None,
        首词和 if 首词量过 else None,
        首词未完 if 首词量过 else 0,
        模型和 if 模型量过 else None,
        模型未完,
        输出和/(解码和/1000) if 输出量过 and 解码和>0 and 输出和>0 else None,
        工具和 if 工具量过 else None,
        工具未完,
        工具墙 if 墙量过 else None,
        总和 if 总量过 else None,
    )
