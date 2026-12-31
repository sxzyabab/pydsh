'持久化会话的存档服务：事件留在内存，经已挂载后端写盘。上游 data.ts 与 index.ts 合并进本文件，读侧就地实现。'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from threading import Condition as 条件变量
lazy from ...依赖.cordis import 服务
lazy from ...基础设施.通用工具 import 当前毫秒
lazy from ...内核.会话 import 会话,会话错误,轮次修复工具,会话分叉错误,会话格式版本,会话事件
lazy from ...模型后端.llm import 调用配置工具
lazy from ..会话持久化 import 会话持久化未找到错误,持久化错误
lazy from .异常 import 存档只读错误,存档日志损坏错误,存档服务不可用错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..会话投影 import 投影定义

__all__=[
    '会话数据持久化工具','状态折叠','顺序队列',
    '只读持久存档','只读转发视图','可写持久存档',
    '持久化存档插件',
]


class 会话数据持久化工具:
    '围绕存档会话头合成与日志校验的操作'

    @staticmethod
    def 构造会话头(标识:str,附带字段:dict|None)->dict:
        '按当代格式合成新头。未给创建时间就用当前毫秒，其余字段只从调用方给的附带字段原样继承'
        附带字段={} if 附带字段 is None else 附带字段
        创建时刻=当前毫秒()
        if 'createdAt' in 附带字段:
            创建时刻=附带字段['createdAt']
        已播种=False
        if 'isSeeded' in 附带字段:
            已播种=附带字段['isSeeded']
        会话头={
            'version':会话格式版本,
            'id':标识,
            'createdAt':创建时刻,
            'isSeeded':已播种,
        }
        #只继承调用方给了的字段；没给的不写进头，读取方按字段缺席处理
        for 键名 in ('cwd','parentSession','origin','delegationDepth','agentPreset'):
            if 键名 in 附带字段:
                会话头[键名]=附带字段[键名]
        return 会话头

    @staticmethod
    def 校验日志(标识:str,会话头:dict,种子:list|None,继承事件数:int|None,事件状态:str,投影列表:list)->dict:
        '''按会话构造时的同一套不变量校验一份日志，交回已校验的头、继承切口与事件列表。

        内核会话没有对外的独立日志校验入口，这里借它的构造与恢复两条入口做同一件事：信封、序号连续性、
        消息形、表面重放与继承切口一次过。构造会按自己的约定往尾部补结束标记，日志校验不该补，
        所以只交回送到手上的那一段。快照模式脱离校验借用值，其余模式就地采纳移交值
        '''
        条数=0 if 种子 is None else len(种子)
        if 事件状态=='snapshot':
            已校验会话=会话.创建(标识,种子,会话头,继承事件数,投影列表)
        else:
            已校验会话=会话.从恢复(标识,种子,会话头,继承事件数,事件状态,投影列表)
        return {'header':已校验会话.header,'inheritedEventCount':已校验会话.inheritedEventCount,'events':已校验会话.日志[:条数]}


@数据类
class 状态折叠:
    '一个状态定义在某份存档上的折叠进度：当前状态，以及它已经反映过的最后一条事件序号'
    定义:object
    状态:object
    序号:int


class 顺序队列:
    '按取号顺序串行。禁止异步，用条件变量发号，失败不挡后面的人。'

    def __init__(自身):
        '建空队列'
        自身._条件=条件变量()
        自身._已发号=0
        自身._轮到=0

    def 进入(自身)->int:
        '取号并等到轮到自己，交回本次的号'
        with 自身._条件:
            本次号=自身._已发号
            自身._已发号+=1
            while 自身._轮到!=本次号:
                自身._条件.wait()
        return 本次号

    def 离开(自身,本次号:int):
        '放下本次的号，唤醒下一位'
        with 自身._条件:
            自身._轮到=本次号+1
            自身._条件.notify_all()


class 只读持久存档:
    '已存会话的头、继承切口、事件与可选写句柄。只读追加会被拒绝。'
    可写=False

    def __init__(自身,日志:dict,上下文:上下文,选项:dict|None=None):
        '日志是已校验的会话：头、继承切口与事件。存档接管那份事件列表，不再复制'
        选项={} if 选项 is None else 选项
        自身.会话头=日志['header']
        自身.继承事件数=日志['inheritedEventCount']
        自身.持久化事件数=选项['persistedEventCount'] if 'persistedEventCount' in 选项 else None
        自身.上下文=上下文
        自身._事件=日志['events']
        自身._句柄=选项['handle'] if 'handle' in 选项 else None
        自身._已存条数=选项['storedCount'] if 'storedCount' in 选项 else 0
        自身._队列=顺序队列()
        自身._折叠=[]
        自身._视图=None
        自身._已关闭=False

    @property
    def 下一条序号(自身)->int:
        '下一条事件的序号，等于当前事件条数'
        return len(自身._事件)

    @property
    def 是否空(自身)->bool:
        '存档里一条事件都没有'
        return len(自身._事件)==0

    def 获取事件快照(自身,起点:int=0,终点排他:int|None=None)->tuple:
        '返回 [起点, 终点排他) 的事件元组。每次都是新元组，调用方手里的不随之后追加变化'
        if 终点排他 is None:
            return tuple(自身._事件[起点:])
        return tuple(自身._事件[起点:终点排他])

    def 查询事件(自身,序号:int)->会话事件|None:
        '按序号取一条事件；序号越出日志给 None'
        if 0<=序号<len(自身._事件):
            return 自身._事件[序号]
        return None

    def 评估状态(自身,定义:投影定义)->object:
        '''在已提交事件上按定义增量折叠出一份状态。

        定义本身标识一份折叠，同一个定义再调只推进新增事件。返回值是内部持有、未冻结的引用，
        调用方当只读用。定义是投影定义：生成初态给空日志的初态，应用是纯转移
        '''
        记录=None
        for 候选 in 自身._折叠:
            if 候选.定义 is 定义:
                记录=候选
                break
        if 记录 is None:
            记录=状态折叠(定义,定义.生成初态(自身.会话头,自身.继承事件数),0)
            自身._折叠.append(记录)
        for 序号 in range(记录.序号,len(自身._事件)):
            记录.状态=定义.应用(记录.状态,自身._事件[序号])
        记录.序号=len(自身._事件)
        return 记录.状态

    def 获取只读视图(自身)->只读持久存档|只读转发视图:
        '只读实例就是自身；可写实例交回一份缓存好的转发视图，之后追加的事件它也看得到'
        if not 自身.可写:
            return 自身
        if 自身._视图 is None:
            自身._视图=只读转发视图(自身)
        return 自身._视图

    def 创建分叉(自身,子标识:str,选项:dict)->可写持久存档:
        '''经本上下文域里的会话服务铸造子会话，交回可写的子存档。

        分叉点必须是本存档里存在的连续序号。共享父前缀止于边界后一位；读打开出来的存档还要受持久化事件数
        限制，这样内存里补出来的中断末轮关闭器不会被子会话共享。子头只从调用方给的字段取，
        没给 cwd 时继承源头的 cwd。子种子由含端点前缀、继承切断标记与分叉结局关闭器三段组成，一次算齐
        '''
        边界=选项['at']
        事件列表=自身.获取事件快照()
        if 边界>=len(事件列表):
            最后序号='无' if len(事件列表)==0 else 事件列表[-1].序号
            raise 会话分叉错误(f'会话数据持久化：分叉边界 {边界} 在会话 "{自身.会话头["id"]}" 里不存在（最后序号 {最后序号}）')
        if 事件列表[边界].序号!=边界:
            raise 会话分叉错误(f'会话数据持久化：分叉边界 {边界} 在会话 "{自身.会话头["id"]}" 里不是连续的序号')
        终止序号=边界+1
        if 自身.持久化事件数 is not None and 自身.持久化事件数<终止序号:
            终止序号=自身.持久化事件数
        附带字段={}
        if 'meta' in 选项 and 选项['meta'] is not None:
            附带字段=dict(选项['meta'])
        if 'cwd' not in 附带字段 and 'cwd' in 自身.会话头:
            附带字段['cwd']=自身.会话头['cwd']
        附带字段['isSeeded']=True
        服务实例=自身.上下文.获取服务('sessionData')
        if 服务实例 is None:
            raise 存档服务不可用错误(f'会话数据持久化：会话 "{自身.会话头["id"]}" 的存档在它的上下文里够不到服务 "sessionData"，不能分叉')
        #标记落在继承切口上，随后的关闭器与它一起落在继承前缀之外
        种子=list(事件列表[:边界+1])
        种子.append(会话事件.从原始({'type':'session/end-seed','seq':边界+1,'time':事件列表[边界].时间戳,'data':{'inherited':True}}))
        子选项={'seed':种子+list(轮次修复工具.打开轮次关闭器(种子,{'kind':'forked'})),'inheritedEventCount':边界+1}
        子选项['parentSource']={'sessionId':自身.会话头['id'],'endSeq':终止序号}
        return 服务实例.创建存档(会话数据持久化工具.构造会话头(子标识,附带字段),子选项)

    def 追加事件(自身,事件列表:list):
        '把已校验的事件接进内存日志；只读实例拒绝'
        if not 自身.可写:
            raise 存档只读错误(f'会话数据持久化：会话 "{自身.会话头["id"]}" 的存档是只读的，不能追加事件')
        for 事件 in 事件列表:
            自身._事件.append(事件)

    def 写出未存事件(自身):
        '''把句柄还没收到的那段后缀写出去：种子、继承或恢复标记，以及进存储之前攒下的恢复关闭器。

        没有句柄时什么也不做。会话进入存储之后提交的活事件由后端的 session/event 监听经同一句柄落盘，
        所以那时再写可能把同一批事件写第二遍。写出与释放共用一条队列，先调用的先执行
        '''
        句柄=自身._句柄
        if 句柄 is None:
            return
        本次号=自身._队列.进入()
        try:
            后缀=list(自身._事件[自身._已存条数:])
            if len(后缀)>0:
                [事件.转字典() for 事件 in 后缀] >> 句柄
            自身._已存条数=len(自身._事件)
        finally:
            自身._队列.离开(本次号)

    def 释放句柄(自身):
        '''释放自有写句柄，幂等。

        释放排在顺序队列尾，先前的写出先跑完。上游把这次释放记成一次性承诺，失败也不重试；
        这里同样只尝试一次，已关闭标记先立
        '''
        句柄=自身._句柄
        if 句柄 is None or 自身._已关闭:
            return
        自身._已关闭=True
        本次号=自身._队列.进入()
        try:
            句柄.关闭()
        finally:
            自身._队列.离开(本次号)


class 只读转发视图:
    '只读视图把读转给源存档，事件与折叠和源共用。'

    def __init__(自身,源存档:只读持久存档):
        '只记下被转发的源存档'
        自身._源存档=源存档

    @property
    def 会话头(自身)->dict:
        '源存档的头'
        return 自身._源存档.会话头

    @property
    def 继承事件数(自身)->int:
        '源存档的继承切口'
        return 自身._源存档.继承事件数

    @property
    def 持久化事件数(自身)->int|None:
        '源存档记下的持久化事件数'
        return 自身._源存档.持久化事件数

    @property
    def 下一条序号(自身)->int:
        '源存档当前的下一条序号'
        return 自身._源存档.下一条序号

    @property
    def 是否空(自身)->bool:
        '源存档是否一条事件都没有'
        return 自身._源存档.是否空

    def 获取事件快照(自身,起点:int=0,终点排他:int|None=None)->tuple:
        '转给源存档取快照'
        return 自身._源存档.获取事件快照(起点,终点排他)

    def 查询事件(自身,序号:int)->会话事件|None:
        '转给源存档按序号查'
        return 自身._源存档.查询事件(序号)

    def 评估状态(自身,定义:投影定义)->object:
        '转给源存档折叠，折叠进度与源存档共用'
        return 自身._源存档.评估状态(定义)

    def 获取只读视图(自身)->只读转发视图:
        '转发视图的只读视图就是自己'
        return 自身

    def 创建分叉(自身,子标识:str,选项:dict)->可写持久存档:
        '转给源存档分叉'
        return 自身._源存档.创建分叉(子标识,选项)


class 可写持久存档(只读持久存档):
    '可写的已存会话存档：把可写标记翻真，其余行为与只读实例共用'
    可写=True


class 持久化存档插件(服务):
    '不注入持久化后端，打开时再解析。'
    可选依赖=['sessions']#没有会话存储就没有解释器

    def __init__(自身,上下文:上下文):
        '以 sessionData 名安装服务；存档层要借本上下文解析服务，所以自己留一份'
        super().__init__(上下文,'sessionData')
        自身.上下文=上下文

    def 获取投影列表(自身)->list:
        '借本域会话存储登记的消息解释器；存储不在线时没有解释器'
        存储=自身.上下文.获取服务('sessions',False)
        if 存储 is None:
            return []
        return 存储.消息投影列表

    def 创建存档(自身,会话头或标识:dict|str,附带字段或选项:dict|None=None,选项:dict|None=None)->可写持久存档:
        '''建一份新会话存档：给完整头，或给标识与附带字段由本服务合成当代格式的头。

        先校验再向后端要写句柄，所以校验失败时不会有句柄漏在外面。本仓库的后端在创建时只记创建意图、
        不接收事件，所以存档一律从已存 0 条起算，种子与分叉日志都由首次写出整份落地。
        分叉子日志在创建时就要整份交给存储，所以它还要补继承切断标记并整份重放表面，
        不合法的子会话在写盘之前失败。第二参数随第一参数的类型变义：给标识时是附带字段，给完整头时是创建选项
        '''
        if isinstance(会话头或标识,str):
            会话头=会话数据持久化工具.构造会话头(会话头或标识,附带字段或选项)
            创建选项={} if 选项 is None else 选项
        else:
            会话头=会话头或标识
            创建选项={} if 附带字段或选项 is None else 附带字段或选项
        投影列表=自身.获取投影列表()
        种子=创建选项['seed'] if 'seed' in 创建选项 else None
        继承事件数=创建选项['inheritedEventCount'] if 'inheritedEventCount' in 创建选项 else None
        日志=会话数据持久化工具.校验日志(会话头['id'],会话头,种子,继承事件数,'snapshot',投影列表)
        if 'parentSource' in 创建选项 and 创建选项['parentSource'] is not None:
            事件列表=日志['events']
            切口=日志['inheritedEventCount']
            #标记只在切口上还没有时才补；复制来的祖先标记更靠前，不算切口的标记
            已标=切口<len(事件列表) and 事件列表[切口].类型=='session/end-seed' and 'inherited' in 事件列表[切口].数据 and 事件列表[切口].数据['inherited'] is True
            if 日志['header']['isSeeded'] and not 已标:
                事件列表.append(会话事件.从原始({'type':'session/end-seed','seq':len(事件列表),'time':当前毫秒(),'data':{'inherited':True}}))
            日志=会话数据持久化工具.校验日志(会话头['id'],日志['header'],事件列表,切口,'shared-frozen',投影列表)
        持久化=自身.上下文.获取服务('sessionPersistence')
        if 持久化 is None:
            return 可写持久存档(日志,自身.上下文)
        #本仓库的后端创建时只认继承事件数；分叉的父来源照上游原样交出，后端不认就忽略
        后端选项={'inheritedEventCount':日志['inheritedEventCount']}
        if 'parentSource' in 创建选项 and 创建选项['parentSource'] is not None:
            后端选项['parentSource']=创建选项['parentSource']
        句柄=持久化.创建(日志['header'],后端选项)
        return 可写持久存档(日志,自身.上下文,{'handle':句柄,'storedCount':0})

    def 打开存档(自身,标识:str,选项:dict)->可写持久存档|只读持久存档:
        '按访问模式打开一份已存会话：write 取得写句柄，read 是打开那一刻的快照'
        if 选项['mode']=='write':
            return 自身.按写模式打开(标识)
        return 自身.按读模式打开(标识)

    def 获取句柄(自身,标识:str,访问:str)->object:
        '向本服务域里的后端要一个句柄；后端没挂上按会话不存在报告'
        持久化=自身.上下文.获取服务('sessionPersistence')
        if 持久化 is None:
            raise 会话持久化未找到错误(标识)
        return 持久化.打开(标识,访问)

    def 按写模式打开(自身,标识:str)->可写持久存档:
        '''取得写句柄，读完已存日志，用合成关闭器关掉被中断的末轮，把关闭器写盘之后才交回存档。

        所以交回的写存档与存储已经一致。读、校验或补写失败都释放句柄；释放也失败时把两条失败一起交出，
        打开失败仍是排在前面的那条。已存条数取真正写到句柄的事件，之后写出只追新增的那些
        '''
        句柄=自身.获取句柄(标识,'write')
        try:
            切片结果=句柄.读取事件切片(0,None)
            已读事件=[会话事件.从原始(记录) for 记录 in 切片结果['events']]
            关闭器=list(轮次修复工具.中断轮次关闭器(已读事件))
            事件列表=已读事件+关闭器
            日志=会话数据持久化工具.校验日志(标识,调用配置工具.结构化克隆(句柄.header),事件列表,句柄.inheritedEventCount,切片结果['eventState'],自身.获取投影列表())
            if len(关闭器)>0:
                [事件.转字典() for 事件 in 关闭器] >> 句柄
            return 可写持久存档(日志,自身.上下文,{'handle':句柄,'storedCount':len(事件列表)})
        except (持久化错误,会话错误,OSError,ValueError,TypeError,RuntimeError) as 错误:
            try:
                句柄.关闭()
            except (持久化错误,OSError,ValueError,TypeError,RuntimeError) as 关闭失败:
                raise ExceptionGroup(f'会话数据持久化：会话 {标识!r} 写打开失败，释放句柄也失败',[错误,关闭失败]) from None
            raise

    def 按读模式打开(自身,标识:str)->只读持久存档:
        '''读完已存日志就释放读句柄；被中断的末轮只在内存里补关闭器，读打开从不写存储。

        校验失败报存档日志损坏，原始校验错误挂在原因上；持久化事件数只数从存储读到的事件
        '''
        句柄=自身.获取句柄(标识,'read')
        try:
            切片结果=句柄.读取事件切片(0,None)
        except (持久化错误,OSError,ValueError,TypeError,RuntimeError) as 错误:
            try:
                句柄.关闭()
            except (持久化错误,OSError,ValueError,TypeError,RuntimeError) as 关闭失败:
                raise ExceptionGroup(f'会话数据持久化：会话 {标识!r} 读打开失败，释放句柄也失败',[错误,关闭失败]) from None
            raise
        句柄.关闭()
        已读事件=[会话事件.从原始(记录) for 记录 in 切片结果['events']]
        事件列表=已读事件+list(轮次修复工具.中断轮次关闭器(已读事件))
        try:
            日志=会话数据持久化工具.校验日志(标识,调用配置工具.结构化克隆(句柄.header),事件列表,句柄.inheritedEventCount,切片结果['eventState'],自身.获取投影列表())
        except (会话错误,ValueError,TypeError,KeyError,IndexError,AttributeError) as 错误:
            raise 存档日志损坏错误(f'会话数据持久化：会话 {标识!r} 的已存日志未通过校验：{错误}') from 错误
        return 只读持久存档(日志,自身.上下文,{'persistedEventCount':len(已读事件)})
