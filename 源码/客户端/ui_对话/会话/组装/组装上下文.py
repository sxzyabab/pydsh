'事件分发、上下文匹配与依赖登记'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from ...异常 import 对话错误
lazy from ...约定.会话 import 会话键工具

__all__=['上下文重放']

发布秩={'none':0,'animation-frame':1,'immediate':2}


@数据类(frozen=True)
class 待定匹配:
    '待并进上下文的定义、标识和匹配'
    定义:object
    标识:object
    匹配:object


class 上下文工具:
    '上下文记录与匹配记录的纯操作：序号比较、快照、合并与发布节奏'

    @staticmethod
    def 最大发布(左:str,右:str)->str:
        '取更高的发布节奏'
        if 发布秩[左]>=发布秩[右]:
            return 左
        return 右

    @staticmethod
    def 末项(列:list)->object|None:
        '空列没有末项'
        if len(列)==0:
            return None
        return 列[-1]

    @staticmethod
    def 起始序号(上下文:会话上下文)->object:
        '上下文的起始事件序号'
        return 上下文.起始序号

    @staticmethod
    def 起始序号键(上下文:会话上下文)->int|float:
        '按起始序号排序，还没有起始的排最后'
        if 上下文.起始序号 is None:
            return float('inf')
        return 上下文.起始序号

    @staticmethod
    def 事件序号键(项:dict)->object:
        '按事件序号排序。匹配与事件记录都是这个形状'
        return 项['event']['seq']

    @staticmethod
    def 插入下标(上下文列:list,序号:object)->int:
        '按起始序号找到插入点'
        低=0
        高=len(上下文列)
        while 低<高:
            中=低+(高-低)//2
            候选=上下文列[中]
            if 候选 is not None and 候选.起始序号<序号:
                低=中+1
            else:
                高=中
        return 低

    @staticmethod
    def 快照(上下文:会话上下文)->dict:
        '交给定义的只读上下文。视图定义在包外按这些键读'
        return {
            'key':上下文.键,
            'kind':上下文.种类,
            'id':上下文.标识,
            'matches':上下文.匹配列,
            'start':上下文.起始,
            'state':上下文.状态,
            'current':上下文.当前,
        }

    @staticmethod
    def 合并匹配(键:str,新增:list,已有:list)->list:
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

    @staticmethod
    def 造匹配(输入:dict,角色:object,位置:object)->dict:
        '一条匹配：事件、角色和位置'
        return {'event':输入['event'],'role':角色,'location':位置}

    @staticmethod
    def 是位置边界(类型:str)->bool:
        '回合或步骤的开始和结束'
        return 类型 in ('turn/start','turn/end','step/start','step/end')

    @staticmethod
    def 要求状态(定义:dict,阶段:str,状态:object)->object:
        'start 和 update 不能返回 None'
        if 状态 is None:
            raise 对话错误('conversation Definition "'+定义['kind']+'" returned undefined from '+阶段+'()')
        return 状态

    @staticmethod
    def 空位置数据()->dict:
        '步和回合都还没有位置数据'
        return {'step':None,'turn':None}


class 会话上下文:
    '''一份按事件累积的上下文。
    匹配只往后追加；状态、当前节点、位置数据与依赖就地改写，
    所以它是可变运行态，不冻结，也不按值比较。'''

    def __init__(自身,定义:dict,标识:object,键:str):
        '新上下文从没有起始、没有状态开始'
        自身.键=键
        自身.种类=定义['kind']
        自身.标识=标识
        自身.定义=定义
        自身.起始序号=None
        自身.起始=None
        自身.匹配列=[]
        自身.状态=None
        自身.修订=0
        自身.当前={}
        自身.位置数据=上下文工具.空位置数据()
        自身.依赖={}

    def 快照(自身)->dict:
        '交给定义的只读上下文'
        return 上下文工具.快照(自身)

    def 读当前(自身,目标:object)->object|None:
        '这个目标上已经物化出的节点'
        return 自身.当前.get(目标)

    def 记当前(自身,目标:object,节点:object):
        '记下这一轮物化出的节点'
        自身.当前[目标]=节点

    def 读位置数据(自身,范围:str)->object:
        '这一步或回合上一次发布的位置数据'
        return 自身.位置数据[范围]

    def 记位置数据(自身,范围:str,数据:object):
        '换掉这一步或回合的位置数据'
        自身.位置数据[范围]=数据

    def 追加匹配(自身,匹配:dict)->bool:
        '按序号追加一条匹配，交回它是不是起始'
        起始=匹配['role']=='start' and 自身.起始 is None
        先前=上下文工具.末项(自身.匹配列)
        if 先前 is not None and 先前['event']['seq']>=匹配['event']['seq']:
            raise 对话错误('conversation Context '+自身.键+' received non-appended Match '+str(匹配['event']['seq']))
        if 起始 and len(自身.匹配列)>0:
            raise 对话错误('conversation Context '+自身.键+' received an update before its start Match')
        自身.匹配列.append(匹配)
        if 起始:
            自身.设起始(匹配)
        return 起始

    def 设起始(自身,匹配:dict|None):
        '换掉起始匹配并同步起始序号'
        自身.起始=匹配
        自身.起始序号=None if 匹配 is None else 匹配['event']['seq']

    def 换匹配(自身,匹配列:list,起始:dict|None):
        '整份换掉匹配列与起始。位置刷新后使用'
        自身.匹配列=匹配列
        自身.设起始(起始)

    def 换状态(自身,状态:object):
        '只换状态。重放期间逐步替换，修订由重放结束时统一抬一次'
        自身.状态=状态

    def 抬修订(自身):
        '抬一次修订号，依赖者据此重放'
        自身.修订+=1

    def 设状态(自身,状态:object):
        '换掉状态并抬修订'
        自身.换状态(状态)
        自身.抬修订()

    def 设依赖(自身,依赖:dict):
        '换掉这一份上下文对前驱的依赖'
        自身.依赖=依赖


class 上下文重放:
    '按事件接受匹配，维护上下文与依赖索引'
    def 匹配输入(自身,输入:dict)->str:
        '分发并接受匹配'
        return 自身.分发输入(输入,自身.接受匹配)

    def 收集输入(自身,输入:dict,待定:dict)->str:
        '先收进待定表，整批再套上'
        def 接受(定义:dict,标识:object,匹配:dict)->str:
            '按上下文键累积'
            键=会话键工具.上下文键(定义['kind'],标识)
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

    def 分发输入(自身,输入:dict,接受:可调用)->str:
        '先解决独占声明，再按角色接受。回退只在没有普通命中时'
        事件=输入['event']
        起始匹配=None
        更新匹配=None
        位置=None
        def 取匹配(角色:str)->dict:
            '同一事件的位置只算一次'
            nonlocal 起始匹配,更新匹配,位置
            if 位置 is None:
                位置=自身.位置.位置于(事件)
            if 角色=='start':
                if 起始匹配 is None:
                    起始匹配=上下文工具.造匹配(输入,角色,位置)
                return 起始匹配
            if 更新匹配 is None:
                更新匹配=上下文工具.造匹配(输入,角色,位置)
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
            发布=上下文工具.最大发布(发布,接受(定义,结果['id'],取匹配(结果['role'])))
            下标+=1
        #普通命中没占这个目标时才走回退
        回退=自身.事件定义.fallbackEntry()
        目标=None if 回退 is None else 回退.get('target')
        if 回退 is not None and 目标 is not None and 目标!=第一 and 目标!=第二 and (其余 is None or 目标 not in 其余):
            结果=回退['match'](事件)
            if 结果 is not None:
                发布=上下文工具.最大发布(发布,接受(回退,结果['id'],取匹配(结果['role'])))
        return 发布

    def 创建上下文(自身,定义:dict,标识:object,键:str)->会话上下文:
        '新建一份上下文并挂到目标索引'
        上下文=会话上下文(定义,标识,键)
        自身.上下文[键]=上下文
        自身.索引目标上下文(上下文)
        return 上下文

    def 接受匹配(自身,定义:dict,标识:object,匹配:dict)->str:
        '追加一条匹配。起始之后才更新状态'
        #沿用同一种类里刚建的那份，没有就新建
        种类列=自身.按种类.get(定义['kind'],[])
        最新=上下文工具.末项(种类列)
        if 最新 is not None and 最新.标识==标识:
            键=最新.键
        else:
            键=会话键工具.上下文键(定义['kind'],标识)
        上下文=自身.上下文.get(键)
        if 上下文 is None:
            上下文=自身.创建上下文(定义,标识,键)
        #序号必须往后追加，起始不能落在已有匹配之后
        起始=上下文.追加匹配(匹配)
        if 起始:
            自身.索引已开始(上下文)
        #记到这个序号上。起始则整段重放，否则只更新状态
        拥有者=自身.按序号.get(匹配['event']['seq'])
        if 拥有者 is None:
            拥有者=[]
            自身.按序号[匹配['event']['seq']]=拥有者
        拥有者.append(上下文)
        if 起始:
            自身.重放一个(上下文)
        elif 上下文.状态 is not None:
            上下文.设状态(上下文工具.要求状态(定义,'update',定义['update'](上下文.快照(),匹配)))
            自身.已修订.add(上下文)
        自身.标脏(上下文)
        发布=定义.get('publication')
        if 发布 is None:
            return 'immediate'
        return 发布(匹配)

    def 应用待定匹配(自身,待定:dict,受影响:set):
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
                if 条目.定义 is not 上下文.定义 or 条目.标识!=上下文.标识:
                    raise 对话错误('conversation Context '+键+' received inconsistent Definition identity')
                拥有者=自身.按序号.get(条目.匹配['event']['seq'])
                if 拥有者 is None:
                    拥有者=[]
                    自身.按序号[条目.匹配['event']['seq']]=拥有者
                拥有者.append(上下文)
                新增.append(条目.匹配)
            新增.sort(key=上下文工具.事件序号键)
            上下文.换匹配(上下文工具.合并匹配(上下文.键,新增,上下文.匹配列),上下文.起始)
            受影响.add(上下文)
            自身.标脏(上下文)

    def 索引目标上下文(自身,上下文:会话上下文):
        '有目标的上下文放进目标集合'
        目标=上下文.定义.get('target')
        if 目标 is None:
            return
        集合=自身.按目标.get(目标)
        if 集合 is None:
            集合=set()
            自身.按目标[目标]=集合
        集合.add(上下文)

    def 标脏(自身,上下文:会话上下文):
        '活动目标上的脏上下文单独记一份'
        if 上下文 in 自身.脏:
            return
        自身.脏.add(上下文)
        目标=上下文.定义.get('target')
        if 目标 is None or 目标 not in 自身.活动目标:
            return
        集合=自身.按目标脏.get(目标)
        if 集合 is None:
            集合=set()
            自身.按目标脏[目标]=集合
        集合.add(上下文)

    def 替换依赖(自身,上下文:会话上下文,依赖:dict):
        '先摘旧依赖，再挂上新的'
        for 项 in 上下文.依赖.values():
            if 项.get('key') is None:
                continue
            当前=自身.依赖者.get(项['key'])
            if 当前 is not None:
                当前.discard(上下文)
                if len(当前)==0:
                    del 自身.依赖者[项['key']]
        上下文.设依赖(依赖)
        for 项 in 依赖.values():
            if 项.get('key') is None:
                continue
            当前=自身.依赖者.get(项['key'])
            if 当前 is None:
                当前=set()
                自身.依赖者[项['key']]=当前
            当前.add(上下文)

    def 刷新匹配位置(自身,变更序号:set)->set:
        '位置变了的匹配重新取位置'
        受影响=set()
        if len(变更序号)==0:
            return 受影响
        for 序号 in 变更序号:
            for 上下文 in 自身.按序号.get(序号,[]):
                受影响.add(上下文)
        for 上下文 in 受影响:
            起始=上下文.起始
            匹配列=[]
            for 匹配 in 上下文.匹配列:
                if 匹配['event']['seq'] not in 变更序号:
                    匹配列.append(匹配)
                    continue
                刷新=dict(匹配)
                刷新['location']=自身.位置.位置于(匹配['event'])
                if 匹配['role']=='start' and 匹配 is 起始:
                    起始=刷新
                匹配列.append(刷新)
            上下文.换匹配(匹配列,起始)
        return 受影响

