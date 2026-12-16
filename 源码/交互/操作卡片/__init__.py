'回答下方的可选操作卡片：propose_action、卡片状态、用户操作和状态通知'
from dataclasses import dataclass as 数据类
from ...依赖.工具 import 设置内部数据
from ...依赖.cordis import 服务
from ...依赖.cordis import 纤程状态
from ...模型后端.llm import harness错误,创建用户消息
from ...内核.工具 import 定义工具
from ...内核.会话 import 追加插件记录
from ...基础设施.通用工具 import 紧凑json编码
from ...基础设施.通用工具 import 是否非负安全整数,是否有限json数字
from . import 类型,投影
from .投影 import 提议动作,操作卡片投影

__all__=['配置','操作卡片','操作卡片错误','插件正在停止','类型','投影','正文变了']

正文变了='action-cards/bodies-changed'#正文表登记或卸下后广播，界面按名字订阅
关闭动作='dismiss'
推导阶段=('replaced',)
终态阶段=('dismissed',)+推导阶段
技能工具='skill'
状态前言=('来自用户动作和后台工作的操作卡片最新状态。'
    +'这些是状态事实，不是要求开始或重试工作。描述进展时用这些回执，而不是更早的提案。')
状态收束='继续处理用户当前的请求。'

@数据类(frozen=True)
class 种类条目:
    '登记进表的一种操作。登记参数仍是调用方传来的 dict'
    技能:object
    邀请:object
    动词:object
    开放阶段:list
    状态指引:object
    状态字段:object
    细节问题:object
    忽略:object
    对齐:object
    执行:object

@数据类
class 轮次技能:
    '这一轮已经加载过的技能。技能集合会继续加名字'
    轮次:object
    技能:set

@数据类(frozen=True)
class 已接受调用:
    '本轮已经收下的一次 propose_action'
    轮次:object
    调用号:object

def 会话序号(值):
    '接纳已有事件位置。内核.会话 未导出 SessionSeq'
    if isinstance(值,bool) or not 是否非负安全整数(值) or not 是否有限json数字(值):
        raise TypeError('SessionSeq 必须是非负安全整数，实际为 '+str(值))
    return int(值)

def 插件正在停止(所有者,正在排空):
    '纤程或祖先已拆除、正在卸载，或本插件已经开始排空'
    纤程=所有者
    while True:
        if 纤程.编号 is None or 纤程.状态==纤程状态.卸载中:
            return True
        父纤程=纤程.父上下文.纤程
        if 父纤程 is 纤程:
            return 正在排空
        纤程=父纤程

class 操作卡片错误(harness错误):
    '被拒绝的 propose_action。消息告诉模型改做什么'
    def __init__(自身,消息,码):
        '记下稳定 code'
        super().__init__(消息,码)

class 配置模式:
    '出卡上限。排队消息达到该数时拒绝 propose_action'
    def 校验数据(自身,数据=None):
        '缺省配置是空对象，排队上限默认 2'
        if 数据 is None:
            数据={}
        if not isinstance(数据,dict):
            raise TypeError('action-cards 配置必须是对象')
        上限=2 if 'queuedMessageLimit' not in 数据 or 数据['queuedMessageLimit'] is None else 数据['queuedMessageLimit']
        if isinstance(上限,bool) or not isinstance(上限,int) or 上限<1:
            raise ValueError('queuedMessageLimit 必须是大于等于 1 的整数')
        return {'queuedMessageLimit':上限}

配置=配置模式()

def 拒绝(原因):
    '没有改任何东西'
    return {'status':'refused','reason':原因}

def 问题文本(问题列表):
    '把种类模式的失败说成模型能改的字段路径'
    if not 问题列表:
        return 'details 非法'
    片段=[]
    for 项 in 问题列表:
        路径=['details']+[str(段) for 段 in 项.路径]
        片段.append('.'.join(路径)+': '+项.消息)
    return 'details 非法：'+'; '.join(片段)

def 取(对象,键):
    '工具执行和事件载荷都可能是字典'
    if isinstance(对象,dict):
        return 对象[键] if 键 in 对象 else None
    return getattr(对象,键,None)

def 解析技能名(值):
    'skill 工具的 name 参数'
    if isinstance(值,dict) and isinstance(值.get('name'),str):
        return 值['name']
    return None

class 操作卡片(服务):
    '卡片工具、种类注册表、会话投影、用户操作和状态通知'
    依赖=['tools','agents','sessionProjections','remoteAccess']
    可选依赖=['sandboxPolicy']#写操作前查只读档；没有策略服务就不判
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '登记 actionCards。直接组合且没有配置时用模式默认值'
        super().__init__(上下文,'actionCards')
        if 配置值 is None or not isinstance(配置值,dict) or 'queuedMessageLimit' not in 配置值:
            配置值=配置.校验数据({} if 配置值 is None else 配置值)
        自身.配置=配置值
        自身.所有者=上下文.纤程
        自身.投影句柄=None
        自身.种类表={}
        自身.已退役=set()
        自身.已加载={}
        自身.本轮加载={}
        自身.已接受={}
        自身.正在关闭=False
        自身.正文表={}
        设置内部数据(自身,服务.初始化,自身.初始化)
        自身.__dict__[服务.初始化]=自身.初始化

    def 读正文(自身):
        '当前动作到正文的映射。界面在读的时候取，不另存一份'
        return 自身.正文表

    def 初始化(自身):
        '登记投影、工具和监听。投影注册表的登记是同步的'
        #actionCards 投影先挂上，句柄留给后来读状态
        自身.ctx.sessionProjections.登记(操作卡片投影)
        自身.投影句柄=操作卡片投影
        #propose_action 的参数和渲染在这一次登记里定死
        工具=定义工具({
            'name':提议动作,
            'description':'在这条回答下方向用户展示一张可选操作卡片。只按点名该动作的技能所指示的方式调用。',
            'parameters':{
                'action':{'type':'string','required':True,'description':'技能给出的动作名。'},
                'title':{'type':'string','required':True,'description':'卡片标题。'},
                'brief':{'type':'string','required':True,'description':'这个动作做什么，使用用户的语言。'},
                'details':{'type':'object','additionalProperties':True,'required':True,'description':'技能为该动作列出的字段。'},
            },
            'output':{
                'schema':{
                    'type':'object',
                    'additionalProperties':False,
                    'properties':{
                        'action':{'type':'string','required':True},
                        'title':{'type':'string','required':True},
                        'invitation':{'type':'string','required':True},
                    },
                },
                'render':渲染卡片,
            },
            'execute':自身._提议,
        })
        自身.ctx.tools.登记(工具)
        #结果、拆除和步前都挂上；卸载时开始排空
        自身.ctx.监听('tools/result',自身._工具结果)
        自身.ctx.监听('agent/disposed',自身._智能体已拆除)
        自身.ctx.监听('agent/pre-step',自身._步前,{'前置':True})
        def 排空():
            '卸载后不再接受新操作。进行中的操作在返回前已经做完'
            def 拆除():
                '开始关闭'
                自身.正在关闭=True
            return 拆除
        自身.ctx.副作用(排空,'action-cards: drain user actions')

    def 登记(自身,种类):
        '为调用方的生存期登记一种操作。带正文的登记进界面表'
        if 'Body' in 种类:
            return 自身._登记正文(种类)
        def 按类型(提案):
            '细节能通过种类模式才把卡片交给种类'
            细节=种类['details'].解析(提案['details'])
            if not 细节.通过:
                return None
            卡片=dict(提案)
            卡片['details']=细节.数据
            return 卡片
        对齐=种类.get('reconcile')
        def 细节问题(细节):
            '通过则没有说明'
            解析=种类['details'].解析(细节)
            if 解析.通过:
                return None
            return 问题文本(解析.问题)
        def 忽略数据(提案,载荷):
            '种类可以不记录忽略数据'
            卡片=按类型(提案)
            if 卡片 is None:
                return None
            忽略=种类.get('dismissal')
            if 忽略 is None:
                return None
            return 忽略(卡片,载荷)
        def 对齐卡片(智能体,提案):
            '细节不再合法的卡片没有可对齐的外部状态'
            if 对齐 is None:
                return None
            卡片=按类型(提案)
            if 卡片 is None:
                return None
            return 对齐(智能体,卡片)
        def 执行种类(智能体,提案,动词,载荷):
            '细节不再合法时，这次操作不可用'
            卡片=按类型(提案)
            if 卡片 is None:
                return 拒绝('unavailable')
            return 种类['act'](智能体,卡片,动词,载荷)
        条目=种类条目(
            种类['skill'],
            种类['invitation'],
            种类['verbs'],
            种类['openPhases'] if 'openPhases' in 种类 and 种类['openPhases'] is not None else [],
            种类.get('statusGuidance'),
            种类.get('statusFields'),
            细节问题,
            忽略数据,
            None if 对齐 is None else 对齐卡片,
            执行种类,
        )
        def 效果():
            '同一动作名只能有一个种类'
            if 种类['action'] in 自身.种类表:
                raise ValueError('action-cards: action "'+种类['action']+'" is already registered')
            自身.种类表[种类['action']]=条目
            def 拆除():
                '卸下种类，但已开始的工作仍可记录'
                自身.种类表.pop(种类['action'],None)
                自身.已退役.add(种类['action'])
            return 拆除
        拆除器=自身.ctx.副作用(效果,'action-cards: kind '+种类['action'])
        def 卸下():
            拆除器()
        return 卸下

    def _登记正文(自身,描述):
        '登记一种动作的界面正文。同一动作再登记就失败'
        动作=描述['action']
        正文类=描述['Body']
        def 画出(份额):
            '把框架份额交给正文'
            属性=dict(份额)
            if isinstance(正文类,type):
                return 正文类(属性)
            return 正文类(属性)
        正文={'render':画出}
        def 发布(正文表):
            '换上新表并广播。订阅方醒来用 读正文 取'
            自身.正文表=正文表
            自身.ctx.广播(正文变了)
        def 挂上():
            '占用这个动作，卸下时删掉'
            if 动作 in 自身.正文表:
                raise RuntimeError('action-cards: "'+动作+'" 的正文已经注册')
            下一=dict(自身.正文表)
            下一[动作]=正文
            发布(下一)
            def 卸下正文():
                '从当前表删掉这一动作'
                再下一=dict(自身.正文表)
                再下一.pop(动作,None)
                发布(再下一)
            return 卸下正文
        拆除器=自身.ctx.副作用(挂上,'action-cards: body '+动作)
        def 卸下正文():
            拆除器()
        return 卸下正文

    def 记录(自身,智能体,决定):
        '把决定写入会话日志。下一轮模型请求会报告它'
        if 决定['action'] not in 自身.种类表 and 决定['action'] not in 自身.已退役:
            raise ValueError('action-cards: 不能为未注册的动作 "'+决定['action']+'" 记录决定')
        if 决定['phase'] in 推导阶段:
            raise ValueError('action-cards: 阶段 "'+决定['phase']+'" 由日志派生，不能记录')
        自身._追加(智能体,决定)

    def 视图(自身,会话):
        '读取一个会话的卡片'
        return 自身._状态(会话)['view']

    def 动作(自身,智能体,调用标识,动词,载荷=None):
        '对已记录的卡片执行用户操作'
        if 自身.正在停止():
            return 拒绝('closing')
        if 智能体 not in 自身.ctx.agents.诸根():
            return 拒绝('not-live-root')
        提案=自身._状态(智能体.session)['view']['proposals'].get(调用标识)
        if 提案 is None:
            return 拒绝('unknown')
        种类=自身.种类表.get(提案['action'])
        if 动词==关闭动作:
            def 跑忽略():
                '忽略这一张卡片'
                return 自身._忽略(智能体,种类,提案,载荷)
            return 自身.ctx.agents.带发起方(智能体,跑忽略)
        政策=None if 种类 is None else 种类.动词.get(动词)
        if 种类 is None or 政策 is None:
            return 拒绝('unavailable')
        if 政策.get('global') is True and not 自身.ctx.remoteAccess.是否允许({'kind':'global'}):
            return 拒绝('access-denied')
        def 跑执行():
            '把这一次操作交给种类'
            return 自身._执行(智能体,种类,提案,动词,政策,载荷)
        return 自身.ctx.agents.带发起方(智能体,跑执行)

    def _状态(自身,会话):
        '读投影。句柄的 stateOf 在中文注册表上是 状态(会话, 键)'
        return 自身.ctx.sessionProjections.状态(会话,'actionCards')

    def _已对齐(自身,智能体,种类,提案,动词):
        '对齐失败或根已关闭时返回拒绝。通过则 None'
        if 种类.对齐 is None:
            return None
        try:
            种类.对齐(智能体,提案)
        except Exception as 错误:
            自身.ctx.日志.警告('无法在 '+动词+' 之前对齐操作卡片 '+str(提案['callId'])+'：'+str(错误))
            return 拒绝('unavailable')
        if 智能体 in 自身.ctx.agents.诸根():
            return None
        return 拒绝('not-live-root')

    def _忽略(自身,智能体,种类,提案,载荷):
        '暂不需要。种类已卸下时仍可忽略尚未开始的卡片'
        if 种类 is not None:
            拒绝结果=自身._已对齐(智能体,种类,提案,关闭动作)
            if 拒绝结果 is not None:
                return 拒绝结果
        决定=自身._状态(智能体.session)['view']['decisions'].get(提案['callId'])
        开放=False if 种类 is None else 决定 is not None and 决定['phase'] in 种类.开放阶段
        if 决定 is not None and (决定['phase'] in 终态阶段 or not 开放):
            return {'status':'settled','decision':决定}
        数据=None if 种类 is None else 种类.忽略(提案,载荷)
        忽略决定={'callId':提案['callId'],'action':提案['action'],'phase':'dismissed'}
        if 数据 is not None:
            忽略决定['data']=数据
        自身._追加(智能体,忽略决定)
        return {'status':'settled','decision':忽略决定}

    def _执行(自身,智能体,种类,提案,动词,政策,载荷):
        '共享检查通过后交给种类'
        拒绝结果=自身._已对齐(智能体,种类,提案,动词)
        if 拒绝结果 is not None:
            return 拒绝结果
        决定=自身._状态(智能体.session)['view']['decisions'].get(提案['callId'])
        if 决定 is not None and 决定['phase'] in 终态阶段:
            return {'status':'settled','decision':决定}
        if 政策.get('writes') is True:
            沙盒=自身.ctx.获取服务('sandboxPolicy',False)
            if 沙盒 is not None and 沙盒.解析({'session':智能体.session}).模式=='read-only':
                return 拒绝('read-only')
        return 种类.执行(智能体,提案,动词,载荷)

    def _追加(自身,智能体,决定):
        '插件记录类型保持 plugin:action-cards/decision'
        追加插件记录(智能体.session,'plugin:action-cards/decision',决定)

    def 是否声明(自身,上下文或智能体):
        '下一步是否为这个智能体声明 propose_action'
        智能体=上下文或智能体['agent'] if isinstance(上下文或智能体,dict) else 上下文或智能体
        技能=自身.已加载.get(智能体)
        if 技能 is None:
            return False
        return any(种类.技能 in 技能 for 种类 in 自身.种类表.values())

    def _提议(自身,参数,执行):
        '检查在线根、排队上限、本轮技能和每轮一张'
        智能体=执行.智能体
        if 智能体 is None or 执行.父令牌 is not None:
            raise 操作卡片错误('直接调用 propose_action，不要从代码里调用。','ACTION_CARD_NESTED')
        if 智能体 not in 自身.ctx.agents.诸根():
            raise 操作卡片错误('卡片只在主对话中提供。','ACTION_CARD_ROOT')
        if 自身._状态(智能体.session)['queued']>=自身.配置['queuedMessageLimit']:
            raise 操作卡片错误('用户已经排队了更多消息；不要展示卡片，简短回答。','ACTION_CARD_QUEUED')
        种类=自身.种类表.get(参数['action'])
        if 种类 is None:
            注册动作清单=', '.join(自身.种类表.keys()) or 'none'
            raise 操作卡片错误('Unknown action "'+str(参数['action'])+'". Registered actions: '+注册动作清单+'.','ACTION_CARD_UNKNOWN')
        轮次=自身.ctx.sessionProjections.状态(智能体.session,'turnBoundary')['lastTurn']
        加载=自身.本轮加载.get(智能体)
        if 加载 is None or 加载.轮次!=轮次 or 种类.技能 not in 加载.技能:
            raise 操作卡片错误('Load skill '+种类.技能+' first, then call propose_action.','ACTION_CARD_SKILL')
        if 参数['title'].strip()=='' or 参数['brief'].strip()=='':
            raise 操作卡片错误('写上标题和简介。','ACTION_CARD_BLANK')
        问题=种类.细节问题(参数['details'])
        if 问题 is not None:
            raise 操作卡片错误(问题,'ACTION_CARD_DETAILS')
        本轮接受记录=自身.已接受.get(智能体)
        提案=自身.视图(智能体.session)['proposals'].values()
        if (本轮接受记录 is not None and 本轮接受记录.轮次==轮次) or any(卡片['turn']==轮次 for 卡片 in 提案):
            raise 操作卡片错误('每回合一张卡片；先前的卡片仍然有效。','ACTION_CARD_LIMIT')
        自身.已接受[智能体]=已接受调用(轮次,执行.调用号)
        return {'action':参数['action'],'title':参数['title'].strip(),'invitation':种类.邀请}

    def 正在停止(自身):
        '所有者纤程正在停，或排空已经开始'
        return 插件正在停止(自身.所有者,自身.正在关闭)

    def _工具结果(自身,派发对象,执行,结果):
        '本会话根直接调用 skill 才激活 propose_action'
        智能体=执行.智能体
        if 智能体 is None:
            return
        if 执行.工具名==提议动作:
            接受记录=自身.已接受.get(智能体)
            if 取(结果,'isError') and 接受记录 is not None and 接受记录.调用号==执行.调用号:
                自身.已接受.pop(智能体,None)
            return
        if 执行.父令牌 is not None or 智能体 not in 自身.ctx.agents.诸根():
            return
        技能名=None
        if 执行.工具名==技能工具 and not 取(结果,'isError'):
            技能名=解析技能名(执行.参数)
        if 技能名 is None or not any(种类.技能==技能名 for 种类 in 自身.种类表.values()):
            return
        轮次=自身.ctx.sessionProjections.状态(智能体.session,'turnBoundary')['lastTurn']
        加载=自身.本轮加载.get(智能体)
        if 加载 is not None and 加载.轮次==轮次:
            加载.技能.add(技能名)
        else:
            自身.本轮加载[智能体]=轮次技能(轮次,{技能名})
        技能集合=自身.已加载.get(智能体)
        if 技能集合 is None:
            技能集合=set()
            自身.已加载[智能体]=技能集合
        技能集合.add(技能名)

    def _智能体已拆除(自身,派发对象,事件):
        '丢掉这个智能体的内存激活'
        智能体=取(事件,'agent')
        自身.已加载.pop(智能体,None)
        自身.本轮加载.pop(智能体,None)
        自身.已接受.pop(智能体,None)

    def _步前(自身,派发对象,载荷,下一步):
        '后续监听器准备好这一步之后，再追加尚未报告的决定'
        决定=下一步()
        return 自身._补通知(载荷,决定)

    def _补通知(自身,载荷,决定):
        '把尚未报告的决定收成一条 action-cards 通知'
        #拒绝或正在停时不追加通知
        if 取(决定,'kind')=='reject' or 自身.正在停止():
            return 决定
        智能体=取(载荷,'agent')
        状态=自身._状态(智能体.session)
        待报=list(状态['pendingStatus'].values())
        if len(待报)==0:
            return 决定
        #待报序号上的决定收成回执，种类指引去重
        回执=[]
        for 项 in 状态['view']['decisions'].values():
            if 项['callId'] in 状态['pendingStatus']:
                回执.append(项)
        指引=[]
        for 项 in 回执:
            种类=自身.种类表.get(项['action'])
            说明=None if 种类 is None else 种类.状态指引
            if 说明 is not None and 说明 not in 指引:
                指引.append(说明)
        #每条回执只留种类声明过的状态字段
        更新=[]
        for 项 in 回执:
            种类=自身.种类表.get(项['action'])
            字段=None if 种类 is None else 种类.状态字段
            数据=项.get('data')
            if 数据 is not None and 字段 is not None:
                数据={键:值 for 键,值 in 数据.items() if 键 in 字段}
            提案=状态['view']['proposals'].get(项['callId'])
            一行={'action':项['action'],'callId':项['callId']}
            if isinstance(提案,dict) and 'title' in 提案:
                一行['title']=提案['title']
            一行['phase']=项['phase']
            if 数据 is not None:
                一行['data']=数据
            更新.append(一行)
        #前言、指引和更新列表合成一条用户消息
        文本=' '.join([状态前言]+指引+[状态收束])+'\n'+紧凑json编码(更新)
        消息=list(决定['messages'])
        消息.append(创建用户消息({
            'source':{
                'kind':'action-cards',
                'through':会话序号(max(待报)),
                'form':'notice',
                'summary':'操作卡片状态已更新',
            },
            'content':[{'type':'text','text':文本}],
        }))
        下一=dict(决定)
        下一['messages']=消息
        return 下一

def 渲染卡片(_参数,值):
    '被接受的调用告诉模型不要复述卡片，并带上种类的邀请'
    return [{'type':'text','text':'卡片已显示在你的回答下方。不要复述它。'+值['invitation']}]

default=操作卡片
