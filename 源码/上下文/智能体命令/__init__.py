'兼容 AGENTS.md 的工作区指令加载器'
import math,weakref
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 获取内部数据,设置内部数据
from ...模型后端.llm import 创建用户消息
from .配置 import 配置,解析配置,工作区基线身份
from .异常 import 智能体命令错误
from .摘要 import 去空白指令摘要
from .文件 import 寻找项目根,加载基线与读到的文件
from .状态 import (
    写回版本缓存,
    把文件转成变更与版本,
    对比磁盘与模型所见,
    构造基线消息,
    调和选项,
)
from .渲染 import (
    渲染工作区上下文,
    计算候选组,
    从展示路径得到位置键,
    从展示路径得到所在目录,
    变更记录,
)
from . import (
    摘要,
)

包名='@deepseek-ai/dsh-agent-instructions'

@数据类(frozen=True)
class 基线准备记录:
    '上一轮基线的身份和预算排除掉的位置'
    身份:str
    排除作用域:object

@数据类(frozen=True)
class 文件触及:
    '一次工具成功后要投影的路径。智能体只留弱引用，避免经会话内部数据把会话钉住'
    智能体引用:object
    路径:str

__all__=['包名','智能体命令插件','配置','解析配置','渲染工作区上下文']

def 深相等(第一条载荷,第二条载荷):
    '比较两条载荷是否相同'
    return 第一条载荷==第二条载荷

def 可见基线来源(智能体,权威消息列表):
    '最新可见基线，没有则为 None'
    for 消息 in reversed(list(权威消息列表)):
        来源=消息['source'] if 'source' in 消息 else None
        if isinstance(来源,dict) and 来源['kind']=='agent-instructions' and 'baseline' in 来源 and 来源['baseline'] is True:
            return 来源
    for 序号 in reversed(list(智能体.session.surface.nodes)):
        事件=智能体.session.events[序号]
        数据=事件['data']
        来源=数据['source'] if 'source' in 数据 else None
        if 事件['type']=='user/message' and isinstance(来源,dict) and 来源['kind']=='agent-instructions' and 'baseline' in 来源 and 来源['baseline'] is True:
            return 来源
    return None

def 是否工作区上下文(消息):
    '来源判别标签'
    来源=消息['source'] if 'source' in 消息 else None
    return isinstance(来源,dict) and 来源['kind']=='agent-instructions'

def 同上下文载荷(第一条载荷,第二条载荷):
    '内容与来源深相等'
    return 深相等(第一条载荷['content'] if 'content' in 第一条载荷 else None,第二条载荷['content'] if 'content' in 第二条载荷 else None) and 深相等(第一条载荷['source'] if 'source' in 第一条载荷 else None,第二条载荷['source'] if 'source' in 第二条载荷 else None)

文件触及工具名=set(('read','write','edit'))

def 执行中的文件路径(执行):
    '不是读写改或参数非法则无路径'
    if 执行.工具名 not in 文件触及工具名:
        return None
    参数=执行.参数
    if not isinstance(参数,dict):
        return None
    if 'file_path' not in 参数:
        return None
    路径=参数['file_path']
    if not isinstance(路径,str):
        return None
    路径=路径.strip()
    return 路径 if len(路径)>0 else None

class 智能体命令插件:
    '组装基线、调和增量，并把期望上下文同步进收件箱'
    依赖=['sessionProjections','workingDirectory']#fs 仍按可选服务读取
    Config=配置

    def __init__(自身,上下文,配置值):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        运行时配置=解析配置(配置值)
        class 指令版本面:
            '对比磁盘时仍按会话取版本表。表在会话内部数据里，没有表时是 None'
            def get(自身,会话,默认=None):
                '没有版本表时交回默认'
                版本表=获取内部数据(会话,'智能体命令.指令版本',None)
                if 版本表 is None:
                    return 默认
                return 版本表

            def __contains__(自身,会话):
                '是否已经记下版本表'
                return 获取内部数据(会话,'智能体命令.指令版本',None) is not None

            def __getitem__(自身,会话):
                '没有版本表时按缺失键'
                版本表=获取内部数据(会话,'智能体命令.指令版本',None)
                if 版本表 is None:
                    raise KeyError(会话)
                return 版本表

            def __setitem__(自身,会话,版本表):
                '把版本表记到这个会话上'
                设置内部数据(会话,'智能体命令.指令版本',版本表)

            def __delitem__(自身,会话):
                '清掉这个会话的版本表'
                if 获取内部数据(会话,'智能体命令.指令版本',None) is None:
                    raise KeyError(会话)
                设置内部数据(会话,'智能体命令.指令版本',None)
        指令版本=指令版本面()
        执行触及={}
        def 拆除投影():
            '丢掉未完成的触及，不打断已经在读的指令'
            执行触及.clear()
        def 投影生命周期():
            '登记拆除器'
            return 拆除投影
        上下文.副作用(投影生命周期,'agent-instructions.projectionLifecycle')
        def 组装(智能体,信号,已声明,待处理,触及路径列表=None):
            '有期望上下文则返回'
            if 触及路径列表 is None:
                触及路径列表=[]
            if 运行时配置.最大字节<=0 or not math.isfinite(运行时配置.最大字节):
                return None
            文件系统=上下文.获取服务('fs')
            if 文件系统 is None:
                return None
            内容=[]
            变更列表=[]
            期望基线=False
            权威消息=list(已声明)
            工作目录=上下文.workingDirectory.ensure(智能体,信号)
            项目根=寻找项目根(工作目录,运行时配置.项目根标记,文件系统,信号)
            身份=工作区基线身份(运行时配置,工作目录,项目根)
            先前准备记录=获取内部数据(智能体.session,'智能体命令.基线准备',None)
            if len(触及路径列表)==0 and len(待处理)>0 and 先前准备记录 is not None and 先前准备记录.身份==身份:
                return 待处理[0]
            可见基线=可见基线来源(智能体,权威消息)
            基线已在=可见基线 is not None
            保留可见基线=(可见基线['baselineIdentity']==身份) if 可见基线 is not None and 'baselineIdentity' in 可见基线 else False
            上次准备记录=获取内部数据(智能体.session,'智能体命令.基线准备',None)
            排除基线作用域=None
            if 保留可见基线 and 上次准备记录 is not None and 上次准备记录.身份==身份:
                排除基线作用域=上次准备记录.排除作用域
            下一准备=None
            #还没有基线，或身份对不上，才重新加载
            if (not 基线已在) or (not 保留可见基线) or 排除基线作用域 is None:
                替换先前基线=基线已在 and (not 保留可见基线)
                指令集=加载基线与读到的文件({
                    'cwd':工作目录,
                    'dshHome':运行时配置.家目录,
                    'agentsHome':运行时配置.智能体家目录,
                    'projectRootMarkers':运行时配置.项目根标记,
                    'maxBytes':运行时配置.最大字节,
                    'maxSourceBytes':运行时配置.最大源字节,
                    'instructionFileCandidates':运行时配置.指令文件候选,
                    'localInstructionFileCandidates':运行时配置.本地指令文件候选,
                    'projectRoot':项目根,
                    'replacePreviousBaseline':替换先前基线,
                },文件系统)
                纳入=指令集.纳入 if 指令集 is not None and 指令集.纳入 is not None else []
                观察=指令集.观察 if 指令集 is not None and 指令集.观察 is not None else []
                基线=把文件转成变更与版本(纳入)
                观察基线=把文件转成变更与版本(观察)
                纳入摘要={}
                for 文件 in 纳入:
                    候选组=计算候选组(从展示路径得到所在目录(文件.展示路径))
                    摘要集=纳入摘要.get(候选组)
                    if 摘要集 is None:
                        摘要集=set()
                        纳入摘要[候选组]=摘要集
                    摘要集.add(去空白指令摘要(文件.内容))
                排除集=set(观察基线.变更表.keys())
                for 位置键 in 基线.变更表.keys():
                    排除集.discard(位置键)
                去重文件=指令集.去重 if 指令集 is not None and 指令集.去重 is not None else []
                #重复内容的胜出者已纳入时，不把这份排除掉，好让它在胜出者消失后晋升
                for 文件 in 去重文件:
                    候选组=计算候选组(从展示路径得到所在目录(文件.展示路径))
                    摘要集=纳入摘要.get(候选组)
                    if 摘要集 is not None and 去空白指令摘要(文件.内容) in 摘要集:
                        排除集.discard(从展示路径得到位置键(文件.展示路径))
                排除基线作用域=排除集
                下一准备=基线准备记录(身份,排除集)
                版本表=指令版本[智能体.session] if 智能体.session in 指令版本 else None
                if 版本表 is None and len(基线.版本表)>0:
                    版本表={}
                    指令版本[智能体.session]=版本表
                if 版本表 is not None:
                    for 位置键,状态 in 基线.版本表.items():
                        版本表[位置键]=状态
                渲染文本=指令集.渲染['text'] if 指令集 is not None else ''
                if (not 保留可见基线) and 指令集 is not None and len(渲染文本)>0:
                    基线内容=构造基线消息(渲染文本)['content']
                    内容.extend(基线内容)
                    替换作用域=set(基线.变更表.keys())
                    替换移除=[]
                    if 替换先前基线:
                        for 变更 in (可见基线['changes'] if 'changes' in 可见基线 else []):
                            if 变更['action']=='remove' or 变更['scope'] in 替换作用域:
                                continue
                            替换移除.append(变更记录('remove',变更['scope'],变更['path']).组字典())
                    基线变更=替换移除+[项.组字典() for 项 in 基线.变更表.values()]
                    变更列表.extend(基线变更)
                    权威消息.append(创建用户消息({
                        'content':基线内容,
                        'source':{
                            'kind':'agent-instructions',
                            'form':'instructions',
                            'baseline':True,
                            'baselineIdentity':身份,
                            'changes':基线变更,
                        },
                    }))
                    期望基线=True
            #基线放进权威消息之后，再跟磁盘上的增量对齐
            本轮调和=调和选项(
                工作目录,
                权威消息,
                待处理,
                保留可见基线,
                触及路径列表,
                项目根,
                排除基线作用域 if 保留可见基线 else None,
            )
            更新=对比磁盘与模型所见(智能体,运行时配置,指令版本,文件系统,本轮调和)
            if 更新 is not None:
                上下文消息=更新.上下文消息
                内容.extend(上下文消息['content'] if 'content' in 上下文消息 and 上下文消息['content'] is not None else [])
                来源=上下文消息['source'] if 'source' in 上下文消息 else None
                if isinstance(来源,dict) and 来源['kind']=='agent-instructions':
                    变更列表.extend(来源['changes'] if 'changes' in 来源 and 来源['changes'] is not None else [])
                写回版本缓存(智能体.session,更新.版本更新,指令版本)
            if 下一准备 is not None:
                设置内部数据(智能体.session,'智能体命令.基线准备',下一准备)
            if len(内容)==0:
                return None
            来源={
                'kind':'agent-instructions',
                'form':'instructions',
                'changes':变更列表,
            }
            if 期望基线:
                来源['baseline']=True
                来源['baselineIdentity']=身份
            return 创建用户消息({'content':内容,'source':来源})
        def 同步收件箱(智能体,已声明,期望):
            '写入或清理下一步工作区上下文'
            待处理=[消息 for 消息 in 智能体.inbox.下一步队列 if 是否工作区上下文(消息)]
            已供给=False
            if 期望 is not None:
                已供给=any(同上下文载荷(消息,期望) for 消息 in 已声明)
                if not 已供给:
                    for 序号 in 智能体.session.surface.nodes:
                        事件=智能体.session.events[序号]
                        if 事件['type']=='user/message' and 同上下文载荷(事件['data'],期望):
                            已供给=True
                            break
            #期望已在权威或表面上就清掉待处理，否则复用或换掉
            if 期望 is None or 已供给:
                for 消息 in 待处理:
                    智能体.inbox.移除(消息['id'])
                return
            可复用=None
            for 消息 in 待处理:
                if 同上下文载荷(消息,期望):
                    可复用=消息
                    break
            if 可复用 is not None:
                for 消息 in 待处理:
                    if 消息 is not 可复用:
                        智能体.inbox.移除(消息['id'])
                return
            被替=待处理[0] if len(待处理)>0 else None
            if 被替 is None:
                智能体.inbox.前置('next-step',期望)
            else:
                智能体.inbox.替换(被替['id'],期望)
            for 消息 in 待处理[1:]:
                智能体.inbox.移除(消息['id'])
        def 组装并同步(智能体,信号,已声明,触及路径列表=None):
            '完成后无返回'
            if 触及路径列表 is None:
                触及路径列表=[]
            待处理=[消息 for 消息 in 智能体.inbox.下一步队列 if 是否工作区上下文(消息)]
            期望=组装(智能体,信号,已声明,待处理,触及路径列表)
            同步收件箱(智能体,已声明,期望)
        def 排队投影(智能体,触及路径):
            '同步串行跑投影；拆除后不再启动'
            try:
                组装并同步(智能体,None,[],[触及路径])
            except Exception as 错误:
                上下文.日志.警告('工作区指令刷新失败：%o',错误)
        def 等待投影(智能体):
            '同步实现下投影已在排队时跑完'
            return
        def 步骤已打开(会话):
            '打开回合内，最近步骤边界必须是开始，且落在该回合起点之后'
            边界=上下文.sessionProjections.状态(会话,'turnBoundary')
            if 边界 is None:
                raise 智能体命令错误('agent-instructions 需要 turnBoundary 会话投影')
            步骤边界=边界['lastStepBoundary'] if 'lastStepBoundary' in 边界 else None
            return 边界['openTurnStartSeq'] is not None and isinstance(步骤边界,dict) and 步骤边界['kind']=='start' and 步骤边界['seq']>边界['openTurnStartSeq']
        def 投影触及(触及):
            '步骤已关闭则立刻排队，否则暂存'
            智能体=触及.智能体引用()
            if 智能体 is None:
                return
            会话=智能体.session
            if not 步骤已打开(会话):
                排队投影(智能体,触及.路径)
                return
            待存=获取内部数据(会话,'智能体命令.步骤触及',None)
            if 待存 is None:
                设置内部数据(会话,'智能体命令.步骤触及',[触及])
            else:
                待存.append(触及)
                设置内部数据(会话,'智能体命令.步骤触及',待存)
        def 会话事件(派发对象,会话,事件):
            '只在 step/end 放出打开步骤里暂存的文件触及'
            if 事件['type']!='step/end':
                return
            待存=获取内部数据(会话,'智能体命令.步骤触及',None)
            if 待存 is None:
                return
            设置内部数据(会话,'智能体命令.步骤触及',None)
            for 触及 in 待存:
                智能体=触及.智能体引用()
                if 智能体 is None:
                    continue
                排队投影(智能体,触及.路径)
        上下文.监听('session/event',会话事件)
        def 会话拆除(派发对象,会话):
            '会话拆除时丢掉暂存的步骤触及'
            设置内部数据(会话,'智能体命令.步骤触及',None)
        上下文.监听('session/disposed',会话拆除)
        def 预步骤(派发对象,参数,下一环):
            '返回进入或拒绝'
            智能体=参数['agent']
            消息列表=参数['messages']
            步骤=参数['step']
            信号=参数['signal'] if 'signal' in 参数 else None
            决定=下一环()
            等待投影(智能体)
            待处理=[消息 for 消息 in 智能体.inbox.下一步队列 if 是否工作区上下文(消息)]
            期望=组装(智能体,信号,消息列表,待处理)
            决定消息=决定['messages'] if 'messages' in 决定 and 决定['messages'] is not None else []
            #拒绝或空的第一步只同步收件箱，不把期望插进本步
            if 决定['kind']=='reject' or (步骤==1 and len(决定消息)==0):
                同步收件箱(智能体,消息列表,期望)
                return 决定
            for 消息 in 待处理:
                智能体.inbox.移除(消息['id'])
            if 期望 is None or any(同上下文载荷(消息,期望) for 消息 in 决定消息):
                return 决定
            最后声明=-1
            for 下标,消息 in enumerate(决定消息):
                if 消息 in 消息列表:
                    最后声明=下标
            进入=list(决定消息)
            进入.insert(最后声明+1,期望)
            结果=dict(决定)
            结果['messages']=进入
            return 结果
        上下文.监听('agent/pre-step',预步骤)
        def 工具结果(派发对象,执行,结果):
            '根执行按步骤边界投影；嵌套执行上交给父令牌'
            令牌=执行.令牌
            触及列表=执行触及.pop(令牌,[])
            有智能体=执行.智能体 is not None
            if (not ('isError' in 结果 and 结果['isError'])) and 有智能体:
                自身路径=执行中的文件路径(执行)
                if 自身路径 is not None:
                    触及列表.append(文件触及(weakref.ref(执行.智能体),自身路径))
            父令牌=执行.父令牌
            if 父令牌 is not None:
                if len(触及列表)>0:
                    if 父令牌 not in 执行触及:
                        执行触及[父令牌]=触及列表
                    else:
                        执行触及[父令牌].extend(触及列表)
                return
            for 触及 in 触及列表:
                投影触及(触及)
        上下文.监听('tools/result',工具结果)

default=智能体命令插件
