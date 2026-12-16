'事件分发、上下文匹配与依赖登记'
from dataclasses import dataclass as 数据类
from ...异常 import 对话错误
from ...约定.会话 import 会话上下文键

@数据类(frozen=True)
class 待定匹配:
    '待并进上下文的定义、标识和匹配'
    定义:object
    标识:object
    匹配:object

__all__=['上下文重放']

发布秩={'none':0,'animation-frame':1,'immediate':2}

def 最大发布(左,右):
    '取更高的发布节奏'
    if 发布秩[左]>=发布秩[右]:
        return 左
    return 右

def 末项(列):
    '空列没有末项'
    if len(列)==0:
        return None
    return 列[-1]

def 起始序号(上下文):
    '上下文的起始事件序号'
    return 上下文['startSeq']

def 插入下标(上下文列,序号):
    '按起始序号找到插入点'
    低=0
    高=len(上下文列)
    while 低<高:
        中=低+(高-低)//2
        候选=上下文列[中]
        if 候选 is not None and 候选['startSeq']<序号:
            低=中+1
        else:
            高=中
    return 低

def 上下文快照(上下文):
    '交给定义的只读上下文'
    return {
        'key':上下文['key'],
        'kind':上下文['kind'],
        'id':上下文['id'],
        'matches':上下文['matches'],
        'start':上下文['start'],
        'state':上下文['state'],
        'current':上下文['current'],
    }

def 合并匹配(键,新增,已有):
    '按事件序号合并。同一序号出现两次就失败'
    合并=[]
    加=0
    现=0
    while 加<len(新增) or 现<len(已有):
        左=新增[加] if 加<len(新增) else None
        右=已有[现] if 现<len(已有) else None
        if 左 is not None and 右 is not None and 左['event']['seq']==右['event']['seq']:
            raise 对话错误('conversation Context '+键+' received duplicate Match '+str(左['event']['seq']))
        if 右 is None or (左 is not None and 左['event']['seq']<右['event']['seq']):
            合并.append(左)
            加+=1
        else:
            合并.append(右)
            现+=1
    return 合并

def 会话匹配(输入,角色,位置):
    '一条匹配：事件、角色和位置'
    return {'event':输入['event'],'role':角色,'location':位置}

def 是位置边界(类型):
    '回合或步骤的开始和结束'
    return 类型 in ('turn/start','turn/end','step/start','step/end')

def 要求状态(定义,阶段,状态):
    'start 和 update 不能返回 None'
    if 状态 is None:
        raise 对话错误('conversation Definition "'+定义['kind']+'" returned undefined from '+阶段+'()')
    return 状态

def 空位置数据():
    '步和回合都还没有位置数据'
    return {'step':None,'turn':None}

class 上下文重放:
    '按事件接受匹配，维护上下文与依赖索引'
    def 匹配输入(自身,输入):
        '分发并接受匹配'
        return 自身.分发输入(输入,自身.接受匹配)

    def 收集输入(自身,输入,待定):
        '先收进待定表，整批再套上'
        def 接受(定义,标识,匹配):
            '按上下文键累积'
            键=会话上下文键(定义['kind'],标识)
            列=待定.get(键)
            if 列 is None:
                列=[]
                待定[键]=列
            列.append(待定匹配(定义=定义,标识=标识,匹配=匹配))
            发布=定义.get('publication')
            if 发布 is None:
                return 'immediate'
            return 发布(匹配)
        return 自身.分发输入(输入,接受)

    def 分发输入(自身,输入,接受):
        '先解决独占声明，再按角色接受。回退只在没有普通命中时'
        事件=输入['event']
        起始匹配=None
        更新匹配=None
        位置=None
        def 取匹配(角色):
            '同一事件的位置只算一次'
            nonlocal 起始匹配,更新匹配,位置
            if 位置 is None:
                位置=自身.位置.位置于(事件)
            if 角色=='start':
                if 起始匹配 is None:
                    起始匹配=会话匹配(输入,角色,位置)
                return 起始匹配
            if 更新匹配 is None:
                更新匹配=会话匹配(输入,角色,位置)
            return 更新匹配
        #先收集这一事件命中的定义
        定义列=自身.命中定义
        结果列=自身.命中结果
        定义列.clear()
        结果列.clear()
        路由=None
        if hasattr(自身.事件定义,'forEvent'):
            路由=自身.事件定义.forEvent(事件['type'])
        if 路由 is None:
            for 定义 in 自身.事件定义.entries():
                结果=定义['match'](事件)
                if 结果 is None:
                    continue
                定义列.append(定义)
                结果列.append(结果)
        else:
            for 路由项 in 路由:
                结果=路由项.匹配(事件)
                if 结果 is None:
                    continue
                定义列.append(路由项.定义)
                结果列.append(结果)
        #同一目标上的独占声明只能有一家
        声明=None
        下标=0
        while 下标<len(结果列):
            if 结果列[下标].get('exclusive'):
                定义=定义列[下标]
                目标=定义.get('target')
                if 目标 is None:
                    raise 对话错误('conversation Definition "'+定义['kind']+'" claims '+事件['type']+' at seq '+str(事件['seq'])+' without a target')
                已声明=None if 声明 is None else 声明.get(目标)
                if 已声明 is not None:
                    raise 对话错误('conversation Definitions "'+已声明+'" and "'+定义['kind']+'" both claim '+事件['type']+' at seq '+str(事件['seq'])+' on target "'+目标+'"')
                if 声明 is None:
                    声明={}
                声明[目标]=定义['kind']
            下标+=1
        #目标已被独占声明的非独占结果跳过，其余按角色接受
        第一=None
        第二=None
        其余=None
        发布='none'
        下标=0
        while 下标<len(结果列):
            定义=定义列[下标]
            结果=结果列[下标]
            目标=定义.get('target')
            if 目标 is not None and not 结果.get('exclusive') and 声明 is not None and 目标 in 声明:
                下标+=1
                continue
            if 目标 is not None and 目标!=第一 and 目标!=第二:
                if 第一 is None:
                    第一=目标
                elif 第二 is None:
                    第二=目标
                else:
                    if 其余 is None:
                        其余=set()
                    其余.add(目标)
            发布=最大发布(发布,接受(定义,结果['id'],取匹配(结果['role'])))
            下标+=1
        #普通命中没占这个目标时才走回退
        回退=自身.事件定义.fallbackEntry()
        目标=None if 回退 is None else 回退.get('target')
        if 回退 is not None and 目标 is not None and 目标!=第一 and 目标!=第二 and (其余 is None or 目标 not in 其余):
            结果=回退['match'](事件)
            if 结果 is not None:
                发布=最大发布(发布,接受(回退,结果['id'],取匹配(结果['role'])))
        return 发布

    def 创建上下文(自身,定义,标识,键):
        '新建一份上下文并挂到目标索引'
        上下文={
            'key':键,
            'kind':定义['kind'],
            'id':标识,
            'definition':定义,
            'startSeq':None,
            'start':None,
            'matches':[],
            'state':None,
            'revision':0,
            'current':{},
            'locationData':空位置数据(),
            'dependencies':{},
        }
        自身.上下文[键]=上下文
        自身.索引目标上下文(上下文)
        return 上下文

    def 接受匹配(自身,定义,标识,匹配):
        '追加一条匹配。起始之后才更新状态'
        #沿用同一种类里刚建的那份，没有就新建
        种类列=自身.按种类.get(定义['kind'],[])
        最新=末项(种类列)
        if 最新 is not None and 最新['id']==标识:
            键=最新['key']
        else:
            键=会话上下文键(定义['kind'],标识)
        上下文=自身.上下文.get(键)
        if 上下文 is None:
            上下文=自身.创建上下文(定义,标识,键)
        #序号必须往后追加，起始不能落在已有匹配之后
        起始=匹配['role']=='start' and 上下文['start'] is None
        先前=末项(上下文['matches'])
        if 先前 is not None and 先前['event']['seq']>=匹配['event']['seq']:
            raise 对话错误('conversation Context '+键+' received non-appended Match '+str(匹配['event']['seq']))
        if 起始 and len(上下文['matches'])>0:
            raise 对话错误('conversation Context '+键+' received an update before its start Match')
        上下文['matches'].append(匹配)
        if 起始:
            上下文['startSeq']=匹配['event']['seq']
            上下文['start']=匹配
            自身.索引已开始(上下文)
        #记到这个序号上。起始则整段重放，否则只更新状态
        拥有者=自身.按序号.get(匹配['event']['seq'])
        if 拥有者 is None:
            拥有者=[]
            自身.按序号[匹配['event']['seq']]=拥有者
        拥有者.append(上下文)
        if 起始:
            自身.重放一个(上下文)
        elif 上下文['state'] is not None:
            上下文['state']=要求状态(定义,'update',定义['update'](上下文快照(上下文),匹配))
            上下文['revision']+=1
            自身.已修订.add(上下文)
        自身.标脏(上下文)
        发布=定义.get('publication')
        if 发布 is None:
            return 'immediate'
        return 发布(匹配)

    def 应用待定匹配(自身,待定,受影响):
        '把收集到的匹配按序号并进已有上下文'
        for 键,条目列 in 待定.items():
            if len(条目列)==0:
                continue
            第一=条目列[0]
            上下文=自身.上下文.get(键)
            if 上下文 is None:
                上下文=自身.创建上下文(第一.定义,第一.标识,键)
            新增=[]
            for 条目 in 条目列:
                if 条目.定义 is not 上下文['definition'] or 条目.标识!=上下文['id']:
                    raise 对话错误('conversation Context '+键+' received inconsistent Definition identity')
                拥有者=自身.按序号.get(条目.匹配['event']['seq'])
                if 拥有者 is None:
                    拥有者=[]
                    自身.按序号[条目.匹配['event']['seq']]=拥有者
                拥有者.append(上下文)
                新增.append(条目.匹配)
            新增.sort(key=lambda 匹配:匹配['event']['seq'])
            上下文['matches']=合并匹配(上下文['key'],新增,上下文['matches'])
            受影响.add(上下文)
            自身.标脏(上下文)

    def 索引目标上下文(自身,上下文):
        '有目标的上下文放进目标集合'
        目标=上下文['definition'].get('target')
        if 目标 is None:
            return
        集合=自身.按目标.get(目标)
        if 集合 is None:
            集合=set()
            自身.按目标[目标]=集合
        集合.add(上下文)

    def 标脏(自身,上下文):
        '活动目标上的脏上下文单独记一份'
        if 上下文 in 自身.脏:
            return
        自身.脏.add(上下文)
        目标=上下文['definition'].get('target')
        if 目标 is None or 目标 not in 自身.活动目标:
            return
        集合=自身.按目标脏.get(目标)
        if 集合 is None:
            集合=set()
            自身.按目标脏[目标]=集合
        集合.add(上下文)

    def 替换依赖(自身,上下文,依赖):
        '先摘旧依赖，再挂上新的'
        for 项 in 上下文['dependencies'].values():
            if 项.get('key') is None:
                continue
            当前=自身.依赖者.get(项['key'])
            if 当前 is not None:
                当前.discard(上下文)
                if len(当前)==0:
                    del 自身.依赖者[项['key']]
        上下文['dependencies']=依赖
        for 项 in 依赖.values():
            if 项.get('key') is None:
                continue
            当前=自身.依赖者.get(项['key'])
            if 当前 is None:
                当前=set()
                自身.依赖者[项['key']]=当前
            当前.add(上下文)

    def 刷新匹配位置(自身,变更序号):
        '位置变了的匹配重新取位置'
        受影响=set()
        if len(变更序号)==0:
            return 受影响
        for 序号 in 变更序号:
            for 上下文 in 自身.按序号.get(序号,[]):
                受影响.add(上下文)
        for 上下文 in 受影响:
            起始=上下文['start']
            匹配列=[]
            for 匹配 in 上下文['matches']:
                if 匹配['event']['seq'] not in 变更序号:
                    匹配列.append(匹配)
                    continue
                刷新=dict(匹配)
                刷新['location']=自身.位置.位置于(匹配['event'])
                if 匹配['role']=='start' and 匹配 is 起始:
                    起始=刷新
                匹配列.append(刷新)
            上下文['matches']=匹配列
            上下文['start']=起始
        return 受影响
