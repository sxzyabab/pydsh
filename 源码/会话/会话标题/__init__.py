'日志驱动会话标题服务、确定性回退与提供方契约。待定是等请求头再交给提供方的一次；在途是已经交给提供方的一次；回退标题从首条人类消息按词数截出'
import threading#推迟的提供方调用
from dataclasses import dataclass as 数据类
from ...依赖.cordis import 服务
from ...依赖.cordis import 纤程状态
from ...模型后端.llm import 是否循环请求
from .异常 import 会话标题错误,会话标题无效错误
from .归一 import 归一化会话标题,回退会话标题

安全整数上限=9007199254740991#与 JS 安全整数一致

def _提取用户消息(事件):
    '提取一条合格的人类文本消息'
    if 事件['type']!='user/message':
        return None
    数据=事件['data']
    来源=数据['source'] if 'source' in 数据 else None
    if 来源 is None or 来源['kind']!='user':
        return None
    内容=数据['content'] if 'content' in 数据 and 数据['content'] is not None else []
    文本块=[]
    for 内容块 in 内容:
        if isinstance(内容块,dict) and 内容块['type']=='text':
            文本块.append(内容块['text'] if 'text' in 内容块 else '')
    文本='\n'.join(文本块)
    if len(归一化会话标题(文本,安全整数上限))==0:
        return None
    return {'seq':事件['seq'],'text':文本}

def _收集标题消息(事件列表,截止序号=None):
    '按序号收集合格人类消息，可选含截止序号'
    消息列表=[]
    for 事件 in 事件列表:
        if 截止序号 is not None and 事件['seq']>截止序号:
            break
        消息=_提取用户消息(事件)
        if 消息 is not None:
            消息列表.append(消息)
    return 消息列表

def _复制标题来源(来源):
    '快照不得别名日志里的来源对象'
    种类=来源['kind'] if isinstance(来源,dict) else None
    if 种类=='fallback':
        return {'kind':'fallback'}
    if 种类=='user':
        return {'kind':'user'}
    if 种类=='provider':
        结果={'kind':'provider','provider':来源['provider']}
        if 'model' in 来源 and 来源['model'] is not None:
            模型=来源['model']
            结果['model']={'provider':模型['provider'],'model':模型['model']}
        return 结果
    raise 会话标题错误('会话标题来源走入了未知种类')

def 折叠会话标题(事件列表):
    '从日志折叠最新标题快照'
    for 事件 in reversed(list(事件列表)):
        if 事件['type']!='session/title':
            continue
        数据=事件['data']
        序列=数据['messageSeqs'] if 'messageSeqs' in 数据 and 数据['messageSeqs'] is not None else []
        return {'title':数据['title'],'messageSeqs':list(序列),'source':_复制标题来源(数据['source']),'eventSeq':事件['seq'],'updatedAt':事件['time']}
    return None

def 校验标题状态(状态):
    'title 投影只接受非空字符串或空'
    if 状态 is None:
        return None
    if not isinstance(状态,str) or len(状态)==0:
        raise ValueError('标题视图必须是非空字符串或 null')
    return 状态

def _校验标题消息(消息):
    '校验一条标题输入消息'
    if not isinstance(消息,dict) or set(消息.keys())!={'seq','text'}:
        raise ValueError('标题输入消息非法')
    序号=消息['seq']
    if isinstance(序号,bool) or not isinstance(序号,int) or 序号<0 or 序号>安全整数上限:
        raise ValueError('标题输入消息的 seq 非法')
    if not isinstance(消息['text'],str):
        raise ValueError('标题输入消息的正文非法')
    return 消息

def 校验标题输入(状态):
    '计数必须与首尾序号成对'
    if not isinstance(状态,dict) or set(状态.keys())!={'first','count','lastSeq'}:
        raise ValueError('标题输入状态的计数必须与首尾消息 seq 配套')
    首条=状态['first']
    次数=状态['count']
    末序号=状态['lastSeq']
    if isinstance(次数,bool) or not isinstance(次数,int) or 次数<0:
        raise ValueError('标题输入状态的计数必须与首尾消息 seq 配套')
    if 末序号 is not None and (isinstance(末序号,bool) or not isinstance(末序号,int) or 末序号<0 or 末序号>安全整数上限):
        raise ValueError('标题输入状态的计数必须与首尾消息 seq 配套')
    if 首条 is not None:
        _校验标题消息(首条)
    是空状态=首条 is None and 末序号 is None and 次数==0
    是成对=首条 is not None and 末序号 is not None and 次数>0 and 首条['seq']<=末序号
    if not 是空状态 and not 是成对:
        raise ValueError('标题输入状态的计数必须与首尾消息 seq 配套')
    return 状态

def 生成标题初值(会话头):
    'title 投影初值。会话头不参与初值'
    return None

def 应用标题事件(状态,事件):
    'title 投影折叠'
    if 事件['type']=='session/title':
        return 事件['data']['title']
    return 状态

def 生成标题视图(状态):
    'title 投影视图'
    return 状态

标题投影定义={
    'key':'title','stateVersion':1,'stateSchema':校验标题状态,
    'init':生成标题初值,
    'apply':应用标题事件,
    'wire':{'viewSchema':None,'view':生成标题视图},
}

空标题输入={'first':None,'count':0,'lastSeq':None}

def _应用标题输入(状态,事件):
    '折叠 titleInput 状态'
    消息=_提取用户消息(事件)
    if 消息 is None:
        return 状态
    首条=状态['first'] if 'first' in 状态 and 状态['first'] is not None else 消息
    次数=状态['count'] if 'count' in 状态 else 0
    return {'first':首条,'count':次数+1,'lastSeq':消息['seq']}

def 生成标题输入初值(会话头):
    'titleInput 投影初值。会话头不参与初值'
    return dict(空标题输入)

标题输入投影定义={
    'key':'titleInput','stateVersion':3,'stateSchema':校验标题输入,
    'init':生成标题输入初值,
    'apply':_应用标题输入,
}

包名='@deepseek-ai/dsh-session-title'
@数据类
class 待定标题:
    '等请求头到来后再交给提供方的那一次'
    登记:object
    修订:int
    截止序号:int

@数据类
class 在途标题:
    '已经交给提供方的那一次'
    登记:object
    修订:int
    截止序号:int

@数据类
class 标题工作:
    '一个会话上标题生成的修订、待定、在途和回退占位'
    修订:int=0
    待定:object=None
    在途:object=None
    回退:object=None

@数据类
class 会话标题配置:
    '回退标题的词数和字节，以及最终标题的字节上限'
    回退最大词数:int
    回退最大字节:int
    最大标题字节:int

@数据类(frozen=True)
class 标题路由:
    '一次标题生成用的提供方和模型。交给生成函数时再组回字典'
    提供方:object
    模型:object

    def 成字典(自身):
        '交给标题提供方时按原键组回'
        return {'provider':自身.提供方,'model':自身.模型}

@数据类(frozen=True)
class 标题模型:
    '提供方结果里拷出来的模型身份。写入会话事件前再组回字典'
    提供方:str
    模型:str

    def 成字典(自身):
        '写入会话事件前按原键组回'
        return {'provider':自身.提供方,'model':自身.模型}

@数据类(frozen=True)
class 标题接受:
    '校验通过的标题、来源序号，以及可选模型'
    标题:str
    消息序号:list
    模型:object=None

class 会话标题配置模式:
    '缺省是 8 个词、80 字节回退、200 字节标题'
    def 校验数据(自身,数据=None):
        '缺省当空对象。三项都必须是正整数，回退不能长过标题上限'
        if 数据 is None:
            数据={}
        if type(数据) is not dict:
            raise 会话标题错误('session-title: 配置必须是对象')
        词数=数据['fallbackMaxWords'] if 'fallbackMaxWords' in 数据 and 数据['fallbackMaxWords'] is not None else 8
        回退字节=数据['fallbackMaxBytes'] if 'fallbackMaxBytes' in 数据 and 数据['fallbackMaxBytes'] is not None else 80
        标题字节=数据['maxTitleBytes'] if 'maxTitleBytes' in 数据 and 数据['maxTitleBytes'] is not None else 200
        for 键名,字段值 in (('fallbackMaxWords',词数),('fallbackMaxBytes',回退字节),('maxTitleBytes',标题字节)):
            if isinstance(字段值,bool) or type(字段值) is not int or 字段值<=0:
                raise 会话标题错误(f'session-title: {键名} 必须是正整数')
        if 回退字节>标题字节:
            raise 会话标题错误('session-title: fallbackMaxBytes 不能超过 maxTitleBytes')
        return 会话标题配置(词数,回退字节,标题字节)

配置模式=会话标题配置模式()
__all__=['包名','会话标题插件','会话标题错误','会话标题无效错误','折叠会话标题','标题投影定义','会话标题配置']

class 会话标题插件(服务):
    '日志驱动标题与可选提供方'
    def __init__(自身,上下文,配置值):
        '以 sessionTitle 名安装服务'
        super().__init__(上下文,'sessionTitle')
        if not isinstance(配置值,会话标题配置):
            配置值=配置模式.校验数据(配置值)
        自身._配置=配置值
        自身._登记=None
        自身._工作={}
        自身._在途={}
        自身._锁=threading.Lock()
        自身._已拆除=False
        上下文.sessionProjections.登记(标题投影定义)
        上下文.sessionProjections.登记(标题输入投影定义)
        上下文.监听('session/event',自身._路由事件)
        def 处理主请求(派发对象,选项,下一步):
            '主循环请求到达时启动待处理标题'
            自身._处理主请求(选项)
            return 下一步()
        上下文.监听('llm/stream',处理主请求,{'全局':True,'前置':True})#插到瀑布最前
        上下文.监听('session/disposed',自身._处理会话拆除)
        def 创建拆除效果():
            '服务拆除'
            def 执行拆除():
                '不再接纳新工作，并等在途标题做完'
                自身._已拆除=True
                if 自身._登记 is not None:
                    自身._登记['closing']=True#晚到结果不得提交
                自身._登记=None
                for 状态 in list(自身._工作.values()):
                    状态.待定=None
                自身._排空工作(自身._在途)
                自身._工作.clear()
            return 执行拆除
        上下文.副作用(创建拆除效果,'sessionTitle lifecycle')

    def _判断服务仍活动(自身):
        '所属插件仍在运行'
        if 自身._已拆除:
            return False
        纤程=自身.ctx.纤程
        return 纤程.编号 is not None and 纤程.状态==纤程状态.已激活

    def _断言服务活动(自身):
        '已卸载则拒绝'
        if not 自身._判断服务仍活动():
            raise 会话标题错误('会话标题服务已拆除')

    def _路由事件(自身,派发对象,会话,事件):
        '按类型分发'
        if not 自身._判断服务仍活动():
            return
        类型=事件['type']
        if 类型=='user/message':
            自身._处理用户消息(会话,事件)
        elif 类型=='request/header':
            自身._处理请求头(会话,事件)

    def 获取标题(自身,会话):
        '读折叠标题'
        return 折叠会话标题(会话.snapshotEvents())

    def 重命名(自身,会话,标题):
        '接受显式用户标题，并钉住后续自动生成'
        自身._断言服务活动()
        if 自身.ctx.sessions.get(会话.id) is not 会话:
            raise 会话标题错误(f'会话 {会话.id!r} 不在本存储中在线')
        归一=归一化会话标题(标题,自身._配置.最大标题字节)
        if len(归一)==0:
            raise 会话标题无效错误('会话标题必须含可见字符')
        状态=自身._获取工作状态(会话)
        自身._前进修订(状态)
        会话.append('session/title',{'title':归一,'messageSeqs':[],'source':{'kind':'user'}})
        结果=自身.获取标题(会话)
        if 结果 is None:
            raise 会话标题错误('改名后的标题折叠失败')
        return 结果

    def 刷新(自身,会话,信号=None):
        '显式重试提供方；没有提供方时改写回退，从而解开用户钉住'
        自身._断言服务活动()
        if 自身.ctx.sessions.get(会话.id) is not 会话:
            raise 会话标题错误(f'会话 {会话.id!r} 不在本存储中在线')
        登记=自身._登记
        输入=自身._读取标题输入(会话)
        末序号=输入['lastSeq'] if 输入 is not None else None
        if 登记 is None or 登记['closing'] or 末序号 is None:
            当前=自身.获取标题(会话)
            首条=输入['first'] if 输入 is not None else None
            if 当前 is not None and 当前['source']['kind']=='user' and 首条 is not None:
                自身._追加回退(会话,首条)
                return 自身.获取标题(会话)
            回退=自身._确保回退(会话)
            return 回退
        状态=自身._获取工作状态(会话)
        修订=自身._前进修订(状态)
        工作=自身._激活在途(待定标题(登记,修订,末序号),状态)
        请求头值=会话.请求头()
        路由=None
        if isinstance(请求头值,dict) and isinstance(请求头值.get('config'),dict):
            路由=标题路由(请求头值['config']['provider'],请求头值['config']['model'])
        return 自身._跟踪任务(lambda:自身._运行提供方(会话,工作,路由),登记)

    def 登记提供方(自身,提供方):
        '登记唯一可选提供方；关闭中的登记可以被替换'
        自身._校验提供方(提供方)
        if 自身._登记 is not None and not 自身._登记['closing']:
            raise 会话标题错误(f'session-title 提供方 {自身._登记["provider"]["id"]!r} 已经登记过了')
        登记={'provider':提供方,'active':{},'closing':False}
        def 创建登记效果():
            '登记并在拆除时等这一代做完'
            自身._登记=登记
            def 拆除这一代():
                '不再提交这一代，并等它做完'
                登记['closing']=True#晚到结果不得提交
                for 状态 in list(自身._工作.values()):
                    待处理=状态.待定
                    if 待处理 is not None and 待处理.登记 is 登记:
                        状态.待定=None
                自身._排空工作(登记['active'])
                if 自身._登记 is 登记:
                    自身._登记=None
            return 拆除这一代
        return 自身.ctx.副作用(创建登记效果,'sessionTitle.register()')

    def _处理用户消息(自身,会话,事件):
        '用户钉住则跳过；否则按提供方节奏挂起，并推迟回退'
        if not 自身._判断服务仍活动():
            return
        来源=事件['data']['source'] if 'source' in 事件['data'] else None
        if 来源 is None or 来源['kind']!='user' or _提取用户消息(事件) is None:
            return
        当前=自身.获取标题(会话)
        if 当前 is not None and 当前['source']['kind']=='user':
            return
        def 执行回退任务():
            '失败只记警告'
            try:
                自身._确保回退(会话)
            except Exception as 错误:
                if not 自身._判断服务仍活动():
                    return
                自身.ctx.日志.警告('会话「'+str(会话.id)+'」：回退标题更新失败：'+str(错误))
        自身._推迟任务(执行回退任务)
        登记=自身._登记
        if 登记 is not None and not 登记['closing']:
            次数=自身._读取标题输入(会话)['count']
            无父='parentSession' not in 会话.header
            应调度=登记['provider']['automatic']=='all-prompts' or (无父 and 次数==1 and 自身.获取标题(会话) is None)
            if 应调度:
                状态=自身._获取工作状态(会话)
                修订=自身._前进修订(状态)
                状态.待定=待定标题(登记,修订,事件['seq'])

    def _处理请求头(自身,会话,事件):
        '请求头序号晚于待处理水位时，用头里的路由启动'
        if not 自身._判断服务仍活动():
            return
        状态=自身._工作.get(会话)
        待处理=状态.待定 if 状态 is not None else None
        if 状态 is None or 待处理 is None or 待处理.截止序号>=事件['seq']:
            return
        配置=事件['data']['header']['config']
        自身._开始待处理(会话,状态,待处理,标题路由(配置['provider'],配置['model']))

    def _处理主请求(自身,选项):
        '路由未变的主循环请求，在步骤已开始且头已对齐时启动'
        if not 自身._判断服务仍活动() or not isinstance(选项,dict) or 'sessionId' not in 选项 or 选项['sessionId'] is None or not 是否循环请求(选项):
            return
        会话=自身.ctx.sessions.get(选项['sessionId'])
        状态=自身._工作.get(会话) if 会话 is not None else None
        待处理=状态.待定 if 状态 is not None else None
        if 会话 is None or 状态 is None or 待处理 is None:
            return
        边界状态=自身.ctx.sessionProjections.状态(会话,'turnBoundary')
        边界=边界状态.get('lastStepBoundary') if isinstance(边界状态,dict) else None
        请求头值=会话.请求头()
        路由=请求头值.get('config') if isinstance(请求头值,dict) else None
        对齐=isinstance(边界,dict) and 边界.get('kind')=='start' and isinstance(路由,dict) and 路由.get('provider')==选项.get('provider') and 路由.get('model')==选项.get('model')
        if not 对齐:
            return
        自身._开始待处理(会话,状态,待处理,标题路由(选项['provider'],选项['model']))

    def _处理会话拆除(自身,派发对象,会话):
        '会话离开后不再提交它的标题'
        自身._工作.pop(会话,None)

    def _开始待处理(自身,会话,状态,待处理,路由):
        '取走这一修订，并在线程里调用提供方'
        if 状态.待定 is 待处理:
            状态.待定=None
        def 执行待处理任务():
            '修订仍当前时才启动'
            if 自身._登记 is not 待处理.登记 or 待处理.登记['closing'] or 自身._工作.get(会话) is not 状态 or 状态.修订!=待处理.修订:
                return
            工作=自身._激活在途(待处理,状态)
            try:
                自身._运行提供方(会话,工作,路由)
            except Exception as 错误:
                if not 自身._判断服务仍活动():
                    return
                自身.ctx.日志.警告('会话「'+str(会话.id)+'」：自动生成标题失败：'+str(错误))
        自身._推迟任务(执行待处理任务,待处理.登记)

    def _运行提供方(自身,会话,工作,路由):
        '执行并接受当前修订'
        try:
            自身._断言当前(会话,工作)
            自身._确保回退(会话)
            自身._断言当前(会话,工作)
            事件列表=会话.snapshotEvents()
            消息列表=_收集标题消息(事件列表,工作.截止序号)
            当前标题=折叠会话标题(事件列表)
            请求={'session':会话,'messages':消息列表}
            if 路由 is not None:
                请求['route']=路由.成字典()
            if 当前标题 is not None:
                请求['currentTitle']=当前标题
            结果=工作.登记['provider']['generate'](请求)
            自身._断言当前(会话,工作)
            接受=自身._校验结果(结果,消息列表)
            来源={'kind':'provider','provider':工作.登记['provider']['id']}
            if 接受.模型 is not None:
                来源['model']=接受.模型.成字典()
            会话.append('session/title',{'title':接受.标题,'messageSeqs':list(接受.消息序号),'source':来源})
            return 自身.获取标题(会话)
        finally:
            状态=自身._工作.get(会话)
            if 状态 is not None and 状态.在途 is 工作:
                状态.在途=None

    def _校验结果(自身,结果,消息列表):
        '对照请求里的消息校验提供方输出'
        if 结果 is None or not isinstance(结果,dict):
            raise 会话标题错误('session-title 提供方返回了非法结果')
        if not isinstance(结果.get('title'),str):
            raise 会话标题错误('session-title 提供方给出的标题必须是字符串')
        标题=归一化会话标题(结果['title'],自身._配置.最大标题字节)
        if len(标题)==0:
            raise 会话标题错误('session-title 提供方返回了空标题')
        序号列表=结果.get('messageSeqs')
        if not isinstance(序号列表,list) or len(序号列表)==0:
            raise 会话标题错误('session-title 提供方必须点名至少一条来源消息 seq')
        顺序={消息['seq']:下标 for 下标,消息 in enumerate(消息列表)}
        接受序号=[]
        先前=-1
        for 序号 in 序号列表:
            合法=not isinstance(序号,bool) and isinstance(序号,int) and 序号>=0 and 序号<=安全整数上限
            位置=顺序.get(序号)
            if not 合法 or 位置 is None or 位置<=先前:
                raise 会话标题错误('session-title 提供方的 messageSeqs 必须是请求里出现过的、去重且升序的 seq')
            接受序号.append(序号)
            先前=位置
        模型=None
        if 'model' in 结果 and 结果['model'] is not None:
            候选=结果['model']
            if not isinstance(候选,dict) or not isinstance(候选.get('provider'),str) or len(候选.get('provider') or '')==0 or not isinstance(候选.get('model'),str) or len(候选.get('model') or '')==0:
                raise 会话标题错误('session-title 提供方结果里的 model 必须含非空的 provider 与 model 字符串')
            模型=标题模型(候选['provider'],候选['model'])
        return 标题接受(标题,接受序号,模型)

    def _断言当前(自身,会话,工作):
        '提供方、修订或会话过期则失败'
        自身._断言服务活动()
        状态=自身._工作.get(会话)
        if 自身._登记 is not 工作.登记 or 状态 is None or 状态.在途 is not 工作 or 状态.修订!=工作.修订 or 自身.ctx.sessions.get(会话.id) is not 会话:
            raise 会话标题错误('会话标题生成状态在没有取消的情况下变了')

    def _激活在途(自身,待处理,状态):
        '发布这一修订的在途调用'
        工作=在途标题(待处理.登记,待处理.修订,待处理.截止序号)
        状态.在途=工作
        return 工作

    def _前进修订(自身,状态):
        '前进修订，旧的在途结果不再提交'
        状态.待定=None
        状态.修订+=1
        return 状态.修订

    def _获取工作状态(自身,会话):
        '获取或创建会话工作状态'
        状态=自身._工作.get(会话)
        if 状态 is None:
            状态=标题工作()
            自身._工作[会话]=状态
        return 状态

    def _读取标题输入(自身,会话):
        '从日志收集标题输入的首条、条数与最后序号；没有合格消息时按空状态'
        消息列表=_收集标题消息(会话.snapshotEvents())
        if len(消息列表)==0:
            return dict(空标题输入)
        return {'first':消息列表[0],'count':len(消息列表),'lastSeq':消息列表[-1]['seq']}

    def _推迟任务(自身,任务,登记=None):
        '把工作放到线程里，拆除时能等它停'
        完成=threading.Event()
        def 执行推迟任务():
            '活动时才执行'
            try:
                if 自身._判断服务仍活动():
                    任务()
            finally:
                完成.set()
                自身._在途.pop(完成,None)
                if 登记 is not None:
                    登记['active'].pop(完成,None)
        线程=threading.Thread(target=执行推迟任务,daemon=True)#后台
        自身._在途[完成]=线程#排空时跳过这个工作自己的线程
        if 登记 is not None:#提供方也要等
            登记['active'][完成]=线程
        线程.start()

    def _跟踪任务(自身,任务,登记):
        '同步执行，但仍计入拆除等待'
        完成=threading.Event()
        当前线程=threading.current_thread()#排空跳过调用方
        自身._在途[完成]=当前线程
        登记['active'][完成]=当前线程
        try:
            return 任务()
        finally:
            完成.set()
            自身._在途.pop(完成,None)
            登记['active'].pop(完成,None)

    def _排空工作(自身,完成表):
        '等待这些完成事件里还没结束、且不是当前线程的工作'
        while len(完成表)>0:
            当前=list(完成表.items())
            for 完成,线程 in 当前:
                if 线程 is threading.current_thread():
                    完成表.pop(完成,None)
                    continue
                完成.wait()
                完成表.pop(完成,None)

    def _校验提供方(自身,提供方):
        '发布前拒绝畸形登记'
        if 提供方 is None or not isinstance(提供方,dict):
            raise 会话标题错误('session-title 提供方必须是对象')
        if not isinstance(提供方.get('id'),str) or len(提供方['id'])==0:
            raise 会话标题错误('session-title 提供方的 id 必须是非空字符串')
        if 提供方.get('automatic') not in ('first-prompt','all-prompts'):
            raise 会话标题错误('session-title 提供方的自动模式非法')
        if not callable(提供方.get('generate')):
            raise 会话标题错误(f'session-title 提供方 {提供方["id"]!r} 需要实现 generate()')

    def _追加回退(自身,会话,首条):
        '用确定性回退覆盖当前标题'
        标题=回退会话标题(首条['text'],自身._配置.回退最大词数,自身._配置.回退最大字节)
        if len(标题)==0:
            return
        会话.append('session/title',{'title':标题,'messageSeqs':[首条['seq']],'source':{'kind':'fallback'}})

    def _确保回退(自身,会话):
        '还没有标题时写第一条确定性回退'
        #已有标题，或首条导不出文本时，这次不写回退
        自身._断言服务活动()
        当前=自身.获取标题(会话)
        if 当前 is not None:
            return 当前
        输入=自身._读取标题输入(会话)
        首条=输入['first'] if 输入 is not None else None
        if 首条 is None:
            return None
        标题=回退会话标题(首条['text'],自身._配置.回退最大词数,自身._配置.回退最大字节)
        if len(标题)==0:
            return None

        #同一会话只让一个线程占住回退占位
        状态=自身._获取工作状态(会话)
        with 自身._锁:
            既有回退事件=状态.回退
            if 既有回退事件 is None:
                等待=threading.Event()
                状态.回退=等待
            else:
                等待=None

        #等待方等占位结束再读；占位方确认仍无标题后写入并唤醒
        if 等待 is None:
            既有回退事件.wait()
            return 自身.获取标题(会话)
        try:
            自身._断言服务活动()
            if 自身.ctx.sessions.get(会话.id) is not 会话:
                raise 会话标题错误(f'会话 {会话.id!r} 不在本存储中在线')
            期间标题=自身.获取标题(会话)
            if 期间标题 is not None:
                return 期间标题
            会话.append('session/title',{'title':标题,'messageSeqs':[首条['seq']],'source':{'kind':'fallback'}})
            return 自身.获取标题(会话)
        finally:
            状态.回退=None
            等待.set()

会话标题插件.依赖=['sessions','sessionProjections']
会话标题插件.Config=配置模式
会话标题插件.name='session-title'
default=会话标题插件
