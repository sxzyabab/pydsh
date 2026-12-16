'会话本体：一条只追加的事件日志，带增量折叠出的请求头、请求上下文、派生消息与工具历史'
from collections.abc import Sequence
from threading import RLock as 重入锁
from ....基础设施.通用工具 import 当前毫秒
from ....工具.值 import 快照json值,是否安全整数
from ....模型后端.llm import 结构化克隆
from .事件发表 import 附着表,收集会话回调,收住会话观察者
from ..头.会话头 import 校验会话头,快照会话头
from .插件记录 import 断言插件记录事件
from ..事件.校验 import 是否普通记录,断言会话事件信封,断言支持的请求头,断言消息事件形
from ..异常 import 会话错误
from ..事件.表面 import 校验会话事件数据
from ..事件.表面折叠 import 表面视图,校验表面元数据
from ..头.请求头 import 折叠请求头
from .工具历史 import 工具历史投影

__all__=['会话','收养会话事件','快照会话事件','增量折叠']

def 收养会话事件(事件):
    '校验一份独占所有的事件，并深冻结其已识别消息，不复制该事件'
    位置=f'会话事件 seq {事件["seq"]}'
    校验会话事件数据(事件,位置)
    校验表面元数据(事件)
    断言消息事件形(事件,位置)
    return 事件

def 快照会话事件(事件):
    '脱离一份事件，同时为其已识别消息保住深不可变'
    return 收养会话事件(结构化克隆(事件))

class 事件序列(Sequence):
    '日志的只读有序视图。索引、切片与迭代在取值那一刻读当前日志，不复制整份历史'
    __slots__=('_日志',)

    def __init__(自身,日志):
        '只记下被观察的那一份日志列表'
        自身._日志=日志

    def __len__(自身):
        return len(自身._日志)

    def __getitem__(自身,键):
        '整数取一条，切片取一份新元组。两者都是即时取值'
        return 自身._日志[键] if isinstance(键,int) else tuple(自身._日志[键])

    def __iter__(自身):
        '按取值那一刻的日志复制一份再迭代，追加不会改变本轮迭代范围'
        return iter(tuple(自身._日志))

    def __reversed__(自身):
        return reversed(tuple(自身._日志))

class 增量折叠:
    '''只追加日志上的增量折叠：游标之前的条目已经折进当前值。

    折叠函数接（新条目列表，当前值）并交回新值；游标随源列表长度推进，
    因此同一个折叠器被反复调用时只处理新追加的部分
    '''
    __slots__=('_折叠','_游标','_值')

    def __init__(自身,折叠,初值=None):
        '记下折叠函数与初值'
        自身._折叠=折叠
        自身._游标=0
        自身._值=初值

    def 取值(自身,源列表):
        '把游标之后的新条目折进当前值并交回它'
        if 自身._游标<len(源列表):
            自身._值=自身._折叠(源列表[自身._游标:],自身._值)
            自身._游标=len(源列表)
        return 自身._值

class 会话:
    '一份只追加的事件日志。在线实例经 sessions.创建，脱离实例经 创建'

    def __init__(自身,标识,种子=None,会话头=None,模式='snapshot',供给继承事件数=None,投影列表=None):
        '铸造一份脱离会话；`snapshot` 脱离校验种子，`detached`/`shared-frozen` 采纳持久化移交值'
        自身.日志=[]
        自身.表面视图=表面视图(自身.日志,0,投影列表 if 投影列表 is not None else [])
        自身._写锁=重入锁()#同一线程的观察者可重入追加
        自身._事件视图=事件序列(自身.日志)
        自身._头折叠=增量折叠(折叠请求头)#request/header 的纪元折叠
        def 折叠上下文(事件列表,当前):
            '后写覆盖：最后一条 request/context 生效'
            for 事件 in 事件列表:
                if 事件['type']=='request/context':
                    当前=dict(事件['data'])
            return 当前
        自身._上下文折叠=增量折叠(折叠上下文)#request/context 的单值折叠
        自身._派生=[]
        自身._派生节点=0
        自身._派生代数=0
        自身._工具历史=工具历史投影()
        历史投影=自身._工具历史
        def 折叠工具历史(事件列表,_当前):
            '逐条喂给工具历史投影，交回它自己'
            for 事件 in 事件列表:
                历史投影.应用(事件)
            return 历史投影
        自身._工具历史折叠=增量折叠(折叠工具历史,历史投影)#工具定义历史
        恢复头=None if 模式=='snapshot' else 校验会话头(标识,会话头)
        if 种子 is not None:
            自身._装入种子(种子,模式)
        自身.firstLiveSeq=len(自身.日志)#英文字段名对齐耐久头，不是方法别名
        自身.header=恢复头 if 恢复头 is not None else 快照会话头(标识,会话头)
        自身._定继承切口(模式,供给继承事件数,种子)

    def _装入种子(自身,种子,模式):
        '逐条校验种子并接进日志。快照模式脱离调用方对象，恢复模式接管原件'
        for 下标,种子事件 in enumerate(种子):
            位置=f'种子事件下标 {下标}'
            if 模式=='snapshot':
                try:
                    快照=快照json值(种子事件)
                except ValueError as 错误:
                    raise 会话错误(f'{位置} 无法无损 JSON 序列化：{错误}') from None
            else:
                快照=种子事件
            断言会话事件信封(快照,下标)
            断言支持的请求头(快照['type'],快照['data'],位置)
            if 快照['seq']!=下标:
                raise 会话错误(f'{位置} 的 seq 为 {快照["seq"]}（期望 {下标}）；种子必须从 0 连续')
            try:
                自身.表面视图.校验下一条(快照)
            except Exception as 错误:
                raise 会话错误(f'{位置} 非法: {错误.args[0] if 错误.args else 错误}')
            自身.日志.append(快照)

    def _定继承切口(自身,模式,供给继承事件数,种子):
        '定下继承了多长的前缀，并补齐 end-seed 标记'
        if 自身.header['isSeeded'] and 种子 is None:
            raise 会话错误('已播种会话必须显式提供构造种子')
        if 自身.header['isSeeded'] and 供给继承事件数 is None:
            raise 会话错误('已播种会话必须提供继承事件条数')
        继承事件数=0 if 供给继承事件数 is None else 供给继承事件数
        if (not 是否安全整数(继承事件数)) or 继承事件数<0:
            raise 会话错误('会话继承事件条数必须是非负安全整数')
        继承事件数=int(继承事件数)
        if (not 自身.header['isSeeded']) and 继承事件数!=0:
            raise 会话错误('未播种会话的继承事件条数必须为 0')
        if 继承事件数>len(自身.日志):
            raise 会话错误('会话继承事件条数超出其事件日志')
        已标种子=自身._是继承标记(继承事件数)
        if 模式=='snapshot' and 自身.header['isSeeded'] and 继承事件数!=len(自身.日志) and not 已标种子:
            raise 会话错误('已播种会话的构造种子必须等于其继承前缀或标出继承切断')
        if 已标种子:
            for 事件 in 自身.日志[继承事件数+1:]:
                if 自身._是继承标记事件(事件):
                    raise 会话错误('会话继承事件条数必须指向最后一条继承标记')
        自身.inheritedEventCount=继承事件数
        自身.firstLifecycleSeq=继承事件数 if 模式=='snapshot' and 自身.header['isSeeded'] else 自身.firstLiveSeq
        有种子=种子 is not None
        if 有种子 and 模式=='snapshot' and 自身.header['isSeeded'] and not 已标种子:
            自身.追加('session/end-seed',{'inherited':True})
        elif 有种子 and not (模式=='snapshot' and 自身.header['isSeeded']):
            最后事件=自身.日志[-1] if 自身.日志 else None
            if 最后事件 is None or 最后事件.get('type')!='session/end-seed':
                自身.追加('session/end-seed',{})

    def _是继承标记(自身,下标):
        '该位置的日志条目是不是继承切断标记'
        return 下标<len(自身.日志) and 自身._是继承标记事件(自身.日志[下标])

    def _是继承标记事件(自身,事件):
        '一条事件是不是继承切断标记'
        return 事件.get('type')=='session/end-seed' and 是否普通记录(事件.get('data')) and 事件['data'].get('inherited') is True

    @property
    def surface(自身):
        '本会话事件日志上的有序表面'
        return 自身.表面视图

    @property
    def 写入锁(自身):
        '本会话的追加锁。存储把它交给在线条目，让脱离与追加互斥'
        return 自身._写锁

    @property
    def id(自身):
        '会话身份，来自其耐久头的那一份拷贝'
        return 自身.header['id']

    @property
    def events(自身):
        '事件日志的只读有序视图；每次取值都反映当前日志，不复制历史'
        return 自身._事件视图

    def snapshotEvents(自身,起点=0,终点排他=None):
        '返回 [起点, 终点排他) 的冻结前缀。整段时给出元组拷贝'
        if 终点排他 is None:
            终点排他=自身.seq
        if 起点==0 and 终点排他==len(自身.日志):
            return tuple(自身.日志)
        return tuple(自身.日志[起点:终点排他])

    @property
    def seq(自身):
        '下一条事件的序号（始终等于日志长度）'
        return len(自身.日志)

    def ownEvents(自身):
        '从精确继承切口起的本包自有事件'
        return 自身.snapshotEvents(自身.inheritedEventCount)

    def _装信封(自身,类型,数据,额外):
        '快照载荷并装出固定信封；额外键已由调用方校验'
        位置=f'会话事件 {类型!r}'
        try:
            数据快照=快照json值(数据)
        except ValueError:
            raise 会话错误(f'{位置} 携带了无法 JSON 序列化的 data') from None
        断言支持的请求头(类型,数据快照,位置)
        事件={'type':类型,'seq':len(自身.日志),'time':当前毫秒(),'data':数据快照}
        事件.update(额外)
        return 事件

    def 追加(自身,类型,数据,表面意图=None):
        """向日志追加一条带类型的事件，并经发表管道同步通知观察者。

        序号分配、校验、进入日志与通知在同一个锁持有内完成，所以并发追加不会拿到重复或跳号的 seq。
        观察者在同一线程上重入追加由重入锁放行。事件一旦进入日志即已提交：观察者失败按监听器收住，
        不改变返回值，也不阻止更后监听器观察同一条已接受事件
        """
        with 自身._写锁:
            额外={}
            if 表面意图 is not None:
                位置=f'会话事件 {类型!r}'
                for 键 in ('surfaceOp','sourceEventSeqs'):
                    if 键 in 表面意图:
                        try:
                            额外[键]=快照json值(表面意图[键])
                        except ValueError:
                            raise 会话错误(f'{位置} 携带了无法 JSON 序列化的 {键}') from None
            事件=自身._装信封(类型,数据,额外)
            校验会话事件数据(事件,f'会话事件 {类型!r} seq {事件["seq"]}')
            自身.表面视图.校验下一条(事件)
            return 自身._提交(事件,'session/event')

    def 追加记录(自身,类型,数据):
        '提交一条 ignorable 插件记录；类型落在 plugin: 文法外或 data 不能 JSON 时不改日志'
        with 自身._写锁:
            try:
                数据快照=快照json值(数据)
            except ValueError:
                raise 会话错误(f'插件记录 {类型!r} 携带了无法 JSON 序列化的 data') from None
            记录={'type':类型,'seq':len(自身.日志),'time':当前毫秒(),'data':数据快照,'ignorable':True}
            断言插件记录事件(记录)
            自身.表面视图.校验下一条(记录)
            自身._提交(记录,'session/event')
            return 记录['seq']

    def _提交(自身,事件,事件名):
        '进入日志并在发表边界外通知观察者。追加与追加记录共用这一条路径；调用方已持有写锁'
        条目=附着表.get(自身)
        if 条目 is None:#脱离会话没人听
            自身.日志.append(事件)
            return 事件
        条目.开追加边界()
        try:
            回调列表=收集会话回调(条目.发出上下文,[条目.载体,事件名,自身,事件])
            自身.日志.append(事件)
            收住会话观察者(条目.发出上下文,事件名,条目.id,[自身,事件],回调列表)
            return 事件
        finally:
            条目.关追加边界()

    def 请求头(自身):
        '日志最后一条头事件之后生效的纪元请求头（增量折叠）'
        return 自身._头折叠.取值(自身.日志)

    def 请求上下文(自身):
        '返回最新已解析的路由元数据（每条 request/context 后写覆盖）'
        return 自身._上下文折叠.取值(自身.日志)

    def 派生消息(自身):
        """通过行走 surfaceOp 标记维护的产消息事件有序序列，派生 LLM 消息历史。

        每个表面节点恰好投影一次；替换或消息投影改写内容代数后重建。返回新鲜浅拷贝，消息对象共享
        """
        表面=自身.surface
        节点列表=表面.nodes
        代数=表面.contentGeneration
        if 代数!=自身._派生代数:
            自身._派生=[]
            自身._派生节点=0
            自身._派生代数=代数
        for 序号 in 节点列表[自身._派生节点:]:
            消息=自身.派生事件消息(自身.日志[序号])
            if 消息:
                自身._派生.append(消息)
        自身._派生节点=len(节点列表)
        return list(自身._派生)

    def 工具历史(自身):
        '把尚未折叠的事件喂进工具历史投影并返回快照'
        自身._工具历史折叠.取值(自身.日志)
        return 自身._工具历史.快照()

    def 派生事件消息(自身,事件):
        '把已提交消息投影应用到一条事件。原耐久事件不变'
        return 自身.表面视图.派生事件消息(事件)

    def 是否自有序号(自身,序号):
        '一个已有事件位置是否在分叉继承前缀之外'
        return 自身.inheritedEventCount<=序号<自身.seq

    @staticmethod
    def 创建(标识,种子=None,会话头=None,继承事件数=None,投影列表=None):
        '通过校验并快照借用的种子事件与存储元数据，铸造一份脱离会话'
        return 会话(标识,种子,会话头,'snapshot',继承事件数,投影列表)

    @staticmethod
    def 从恢复(标识,种子,会话头,继承事件数,事件状态,投影列表=None):
        '通过采纳独立拥有的种子，恢复一份脱离会话'
        return 会话(标识,种子,会话头,事件状态,继承事件数,投影列表)
