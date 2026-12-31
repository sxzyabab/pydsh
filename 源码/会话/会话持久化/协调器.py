from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from dataclasses import dataclass as 数据类
lazy from threading import Event as 同步事件,Lock as 锁#在途空事件与串行表锁
lazy from ...依赖.工具 import 聚合错误#后端拆除失败聚合
lazy from ...内核.会话 import (
    轮次修复工具,#被打断回合的合成关闭事件
)
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy from ...模型后端.llm import 调用配置工具
lazy from .冷读缓存 import 会话冷读缓存,冷读源,检查视图
lazy from .写后 import 会话写后
lazy from .异常 import 持久化错误,会话持久化未找到错误,会话持久化损坏错误,会话格式不支持错误
lazy from .存储契约 import 存储契约工具
lazy from .旧数据升级 import 存储事件升级器
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件

默认冷读缓存容量=5
默认写批最大延迟毫秒=200
写批延迟上限毫秒=定时器延迟上限毫秒


class 活控制器:
    '一份活会话的写控制器。初始化错误在这里挂住，交给之后的冲洗上抛'
    def __init__(自身,写入:会话写后):
        '挂上这一会话的写后控制器'
        自身.写入=写入#会话写后
        自身.初始化错误=None#创建时记下的失败，冲洗时上抛

    def 记下初始化失败(自身,错误:BaseException):
        '创建阶段失败只挂住，等冲洗上抛'
        自身.初始化错误=错误


class 会话记账:
    '磁盘写入记账：已落盘条数即下一条 seq。未物化只登记意图，继承事件数只对已播种会话有意义'
    def __init__(自身,会话头:dict,已落盘条数:int,是否已物化:bool,写主:会话|None=None,继承事件数:int=0):
        '记下一条会话在本后端的写入事实'
        自身.会话头=会话头
        自身.已落盘条数=已落盘条数
        自身.是否已物化=是否已物化
        自身.写主=写主#持写主的那份活会话；None 表示没人持有写权
        自身.继承事件数=继承事件数

    def 追加已落盘(自身,条数:int):
        '一批写下去后推进游标，并标记磁盘上已有产物'
        自身.是否已物化=True
        自身.已落盘条数+=条数

    def 认领写主(自身,活会话:会话):
        '把写权交给一份在线会话'
        自身.写主=活会话

    def 由写主持有(自身,活会话:会话)->bool:
        '写权是否正由这份在线会话持有'
        return 自身.写主 is 活会话

    def 无人持有(自身)->bool:
        '写权是否空着'
        return 自身.写主 is None

    def 重置为(自身,会话头:dict,游标:int,继承事件数:int):
        '按一份冷读结果重设记账：头、游标与继承切点都换成磁盘上那一份'
        自身.会话头=会话头
        自身.已落盘条数=游标
        自身.是否已物化=True
        自身.继承事件数=继承事件数#已播种会话写批时要编进头行


@数据类(frozen=True)
class 撕裂标记:
    '日志尾部的物理损伤。截断位置原样交回，已恢复事件待补写。'
    截断到:object
    已恢复:tuple=()


@数据类(frozen=True)
class 物理载荷:
    '后端交回的一份已存载荷：原始字典、已升级校验的事件元组与事件状态。原始字典的键由后端契约固定，本包只读'
    原始:dict
    事件:tuple
    事件状态:str

    def 会话头(自身)->dict:
        '载荷里的逻辑会话头'
        return 自身.原始['meta']

    def 继承事件数(自身)->int:
        '载荷里的继承切点；后端没写就是 0'
        return 自身.原始['inheritedEventCount'] if 'inheritedEventCount' in 自身.原始 else 0

    def 修订(自身)->object:
        '载荷里的不透明修订令牌；后端不给就是 None'
        return 自身.原始['revision'] if 'revision' in 自身.原始 else None

    def 物理损伤(自身)->object:
        '载荷里的物理损伤；后端不给就是 None'
        return 自身.原始['撕裂标记'] if '撕裂标记' in 自身.原始 else None


@数据类(frozen=True)
class 修复提交:
    '冷读修复提交成功时带回的冷读源和记账'
    冷读源:object
    状态:object


class 持久化协调器:
    '与后端无关的写路径编排。后端把读写委托给这里。'
    def __init__(自身,上下文:上下文,后端:object,选项:dict|None=None):
        '安装写路径。选项里的缓存大小和写批延迟由 jsonl 配置模式在加载处核过'
        if 选项 is None:
            选项={}
        冷读容量=选项['preparedSessionCacheSize'] if 'preparedSessionCacheSize' in 选项 else 默认冷读缓存容量
        写批延迟=选项['writeBatchMaxDelayMs'] if 'writeBatchMaxDelayMs' in 选项 else 默认写批最大延迟毫秒
        自身.上下文=上下文
        自身.后端=后端
        自身.写批最大延迟毫秒=写批延迟
        自身.状态表={}#id到会话状态
        自身.活表={}#活会话控制器
        自身.退役表={}#id到退役结束事件
        自身.串行门={}#id到串行锁
        自身.表锁=锁()#保护串行门与在途计数
        自身.在途数=0#尚未结束的串行操作
        自身.在途空=同步事件()#在途数为 0 时置位
        自身.在途空.set()#一开始没有在途操作
        自身.冷读缓存=会话冷读缓存(冷读容量)
        自身.安装写路径()

    def 后端名(自身)->str:
        '人类可读的后端名，用于拆除失败的聚合错误'
        return 自身.后端.name

    @staticmethod
    def 种子覆盖前缀(种子:list,前缀:list|tuple)->bool:
        '活会话种子是否精确再现一份已持久前缀。两边都是事件对象，按线值比较'
        if len(前缀)>len(种子):
            return False
        下标=0
        for 事件 in 前缀:
            种子事件=种子[下标]
            if 种子事件 is None:
                return False
            if 紧凑json编码(种子事件.转字典(),排序键=True)!=紧凑json编码(事件.转字典(),排序键=True):
                return False
            下标+=1
        return True

    def 创建核心(自身,会话头:dict):
        '纯惰性：只记录意图。直到第一次追加才有产物'
        标识=会话头['id']
        if 标识 in 自身.状态表 or 标识 in 自身.冷读缓存:
            raise 持久化错误(f'会话 {标识!r} 在本后端已存在')
        if 自身.后端.loadStored(标识) is not None:
            raise 持久化错误(f'会话 {标识!r} 磁盘上已有持久化日志；请 load/resume 而不是创建')
        自身.状态表[标识]=会话记账(会话头,0,False)

    def 追加核心(自身,标识:str,事件列表:list):
        '每条追加路径都汇到这里。句柄的追加与写后的批写都走它，游标只有一个主人'
        if len(事件列表)==0:
            return
        字典列表=[事件.转字典() for 事件 in 事件列表]
        存储事件升级器(标识).断言受支持(字典列表)#拒绝无法回放的遗留
        自身.冷读缓存.使失效(标识)
        if 标识 not in 自身.状态表:
            自身.状态表[标识]=自身.收养(标识)
        状态=自身.状态表[标识]
        下标=0
        for 事件 in 事件列表:
            期望=状态.已落盘条数+下标
            if 事件.序号!=期望:#seq对不上游标
                raise 持久化错误(
                    f'会话 {标识!r} 追加 seq 不匹配：下标 {下标} 期望 {期望}，实际 {事件.序号}')
            下标+=1
        自身.后端.appendBatch(状态.会话头,字典列表,状态.是否已物化,状态.继承事件数)
        状态.追加已落盘(len(事件列表))
        自身.冷读缓存.使失效(标识)

    def 登记已打开(自身,标识:str,已存:dict):#登记已打开会话
        '写打开后在协调器建记账：游标就是已存事件条数，磁盘上已有产物'
        自身.状态表[标识]=会话记账(
            已存['meta'],len(已存['events']),True,
            继承事件数=已存['inheritedEventCount'] if 'inheritedEventCount' in 已存 else 0)

    def 追加经句柄(自身,标识:str,事件列表:list):#写句柄的追加入口
        '写句柄直接追加一批：同一 id 串行，仍由本协调器记唯一游标'
        def 追加一次():
            '串行追加'
            return 自身.追加核心(标识,事件列表)
        return 自身.串行化(标识,追加一次)

    def 检查(自身,标识:str,信号:object=None)->dict:
        '检查一个逻辑会话，不发布也不提交恢复。交回按原键组的视图字典'
        def 后台冷读()->冷读源:
            '串行冷读并修复'
            return 自身.冷读并修复(标识)
        def 冷加载()->冷读源:
            '串行冷加载'
            return 自身.串行化(标识,后台冷读)
        while True:#修订变了就再来一轮
            if 标识 in 自身.退役表:
                自身.等待退役(标识,信号)
            活视图=自身._活视图(标识)
            if 活视图 is not None:
                return 活视图.转字典()
            try:
                源=自身.冷读缓存.检查(标识,冷加载)
            except BaseException as 错误:
                return 自身._冷检查失败(标识,错误).转字典()#取消优先或上抛
            try:#有在册会话则借活视图，否则核对修订
                活视图=自身._活视图(标识)
                if 活视图 is not None:
                    return 活视图.转字典()
                def 后台核对()->bool:
                    '串行核对冷读源修订'
                    return 自身.冷读源是否当前(源,信号)
                仍当前=自身.串行化(标识,后台核对,信号)
                活视图=自身._活视图(标识)
                if 活视图 is not None:
                    return 活视图.转字典()
                if 仍当前:
                    return 源.视图.转字典()
                if 自身.冷读缓存.丢弃就绪(标识,源):#陈旧但仍在加载
                    return 源.视图.转字典()#仍借用该视图
            except BaseException as 错误:
                return 自身._冷检查失败(标识,错误).转字典()#取消优先或上抛

    def _活视图(自身,标识:str)->检查视图|None:
        '这个 id 已经在线就给它的共享检查视图，否则 None'
        在册会话=自身.上下文.sessions.获取(标识)
        return None if 在册会话 is None else 自身.检查活会话(在册会话)

    def _冷检查失败(自身,标识:str,错误:BaseException)->检查视图:
        '冷检查失败时，若期间已经有会话上线就借它的视图，否则把原错误抛出去'
        try:
            在册会话=自身.上下文.sessions.获取(标识)
            if 在册会话 is not None:
                return 自身.检查活会话(在册会话)
        except BaseException as 取消错误:
            raise 取消错误
        raise 错误

    def _读校验物理载荷(自身,标识:str,信号:object=None)->物理载荷:
        '''读一份存储载荷，跑完标识、版本、词汇三道门。

        交回物理载荷；事件已按后端给的状态收养或快照过，原始字典保留 revision 与 撕裂标记
        '''
        原始=自身.后端.loadStored(标识,信号)
        if 原始 is None:
            raise 会话持久化未找到错误(标识)
        会话头=原始['meta']
        事件列表=原始['events']
        事件状态=原始['eventState'] if 'eventState' in 原始 else 'detached'#共享冻结可以就地收养，其余必须脱离
        存储契约工具.断言已存标识(标识,会话头)
        存储契约工具.断言版本(会话头,自身.产物位置(会话头))
        升级器=存储事件升级器(标识)
        if 事件状态=='shared-frozen':
            事件列表=升级器.收养(list(事件列表))
        else:
            事件列表=升级器.快照(事件列表)
            事件状态='detached'
        存储契约工具.校验词汇(会话头,事件列表,自身.产物位置(会话头))
        return 物理载荷(原始,tuple(事件列表),事件状态)

    def 冷读并修复(自身,标识:str)->冷读源:
        '冷读一份存储日志，在内存里补齐中断的轮次，建出未发布的会话并缓存'
        try:
            载荷=自身._读校验物理载荷(标识)
            存储事件=载荷.事件
            事件状态=载荷.事件状态
            会话头=载荷.会话头()
            关闭事件列表=tuple(轮次修复工具.中断轮次关闭器(存储事件))
            平衡=存储事件+关闭事件列表
            if len(关闭事件列表)>0:#合成关闭器让图脱离原持有方
                事件状态='detached'
            活会话=自身.上下文.sessions.准备(标识,{
                'seed':list(平衡),
                'meta':会话头,
                'inheritedEventCount':载荷.继承事件数(),
                'eventState':事件状态,
            })
            视图=检查视图(活会话.header,载荷.继承事件数(),tuple(平衡),事件状态)
            return 冷读源(视图,活会话,载荷.修订(),载荷.物理损伤(),关闭事件列表)
        except 会话格式不支持错误:
            raise#格式拒绝原样抛，不包装
        except BaseException as 错误:
            raise 会话持久化损坏错误(f'已存会话 {标识!r} 校验失败: {错误}',错误)

    def 提交修复(自身,源:冷读源)->修复提交|None:
        '把一份冷读源的物理修复写进存储，并建立无拥有方的耐久游标'
        标识=源.视图.会话标识()
        既有状态=自身.状态表.get(标识)
        if 既有状态 is not None and not 既有状态.无人持有():
            raise 持久化错误(f'会话 {标识!r} 已有活持久化拥有方')
        if not 自身.冷读源是否当前(源):
            return None
        if 源.撕裂标记 is not None or len(源.关闭事件)>0:
            自身.后端.commitRepair(源.视图.会话头,源.撕裂标记,[事件.转字典() for 事件 in 源.关闭事件])
            return None#让调用方重试
        状态=既有状态 if 既有状态 is not None else 会话记账(源.视图.会话头,0,False)
        状态.重置为(源.视图.会话头,源.视图.事件条数(),源.视图.继承事件数)#已有记账也换成磁盘上那一份
        自身.状态表[标识]=状态
        return 修复提交(源,状态)

    def 冷读源是否当前(自身,源:冷读源,信号:object=None)->bool:
        '一份缓存源是否仍点名当前耐久日志修订'
        return 自身.后端.readStoredRevision(源.视图.会话标识(),信号)==源.修订

    def 检查活会话(自身,活会话:会话)->检查视图:
        '从已经活着的 Session 借用一份不可变视图'
        return 检查视图(活会话.header,活会话.inheritedEventCount,活会话.events,'shared-frozen')

    def 等待退役(自身,标识:str,信号:object=None):
        '等到这个会话的退役结束。没有正在退役则立刻返回'
        结束=自身.退役表.get(标识)
        if 结束 is None:
            return
        结束.wait()

    def 串行化(自身,标识:str,操作:可调用,信号:object=None)->object:
        '同一会话 id 在调用线程串行执行，返回操作的返回值'
        with 自身.表锁:
            串行锁=自身.串行门.get(标识)
            if 串行锁 is None:
                串行锁=锁()
                自身.串行门[标识]=串行锁
            自身.在途数+=1
            自身.在途空.clear()
        try:
            with 串行锁:
                return 操作()
        finally:
            with 自身.表锁:
                自身.在途数-=1
                if 自身.在途数==0:
                    自身.在途空.set()

    def 收养(自身,标识:str)->会话记账:
        '为已在存储中发现、但尚未在内存中的会话构建状态'
        while True:#修订重试
            源=自身.冷读缓存.取走就绪(标识)
            if 源 is None:
                源=自身.冷读并修复(标识)
            提交=自身.提交修复(源)
            if 提交 is not None:
                return 提交.状态

    def 产物位置(自身,会话头:dict)->dict|None:
        '后端能定位产物就给位置，否则 None'
        return 自身.后端.locate(会话头)

    def 安装写路径(自身):
        '安装写路径监听器与拆除 effect'
        上下文=自身.上下文
        名=自身.后端名()
        #拆除时先冲洗活会话，等在途串行操作清空，再关后端
        def 收尾(拆除错误:BaseException|None):
            '无论排空成败都关闭后端；排空失败优先，其次关闭失败'
            关闭错误=None
            try:
                自身.后端.close()
            except BaseException as 错误:
                关闭错误=错误
            if 拆除错误 is not None:
                raise 拆除错误
            if 关闭错误 is not None:
                raise 关闭错误
        def 拆除():
            '排空活会话并关闭后端。冲洗失败收集后，等在途串行操作结束再收尾'
            错误列表=[]
            try:
                for 活会话 in list(自身.活表.keys()):
                    try:#单个冲洗失败不打断其余
                        自身.冲洗(活会话)
                    except BaseException as 错误:
                        错误列表.append(错误)
            except BaseException as 错误:
                收尾(错误)
                return
            while True:
                自身.在途空.wait()
                with 自身.表锁:#确认没有新的在途
                    if 自身.在途数==0:
                        break
            if len(错误列表)>0:
                收尾(聚合错误(错误列表,名+' 拆除失败'))
                return
            收尾(None)
        def 装拆除()->可调用:
            '登记拆除副作用'
            return 拆除
        上下文.副作用(装拆除,名+' write path')

        def 会话已创建(派发对象:object,活会话:会话):
            '创建时捕获头，并持久化分叉的种子一次'
            自身.获取或创建活控制器(活会话)
        上下文.监听('session/created',会话已创建)
        def 会话事件(派发对象:object,活会话:会话,事件:会话事件):
            '每个活会话的事件都经它自己的写后控制器做有界批写'
            活=自身.获取或创建活控制器(活会话)
            活.写入.入队(事件)
        上下文.监听('session/event',会话事件)
        def 会话冲洗(派发对象:object,活会话:会话):
            '调用方把flush当作缓冲写入的立即耐久屏障'
            return 自身.冲洗(活会话)
        上下文.监听('session/flush',会话冲洗)
        def 会话已拆除(派发对象:object,活会话:会话):
            '会话拆除只观察，因此退役自己包含失败'
            自身.退役(活会话)
        上下文.监听('session/disposed',会话已拆除)
        for 活会话 in 上下文.sessions.列出():
            自身.获取或创建活控制器(活会话)#HMR播种

    def 退役(自身,活会话:会话):
        '排空一个已拆除会话。别的线程可以等到这次结束'
        if 活会话 not in 自身.活表:
            return
        结束=同步事件()
        自身.退役表[活会话.id]=结束#先登记，等待方才能看见
        try:
            自身.退役核心(活会话)
        except BaseException as 错误:
            自身._警告退役失败(活会话.id,错误)
        finally:#成败都忘掉并放开等待方
            if 自身.退役表.get(活会话.id) is 结束:#仍是这次
                del 自身.退役表[活会话.id]
            结束.set()

    def 退役核心(自身,活会话:会话):
        '排空并释放一个精确已拆除 Session 生命周期拥有的状态'
        标识=活会话.header['id']
        def 释放():
            '丢掉活控制器与可选状态'
            if 活会话 in 自身.活表:
                del 自身.活表[活会话]
            状态=自身.状态表.get(标识)
            if 状态 is not None and 状态.由写主持有(活会话):#本生命周期拥有则丢掉状态
                del 自身.状态表[标识]
        自身.冲洗(活会话)#先刷耐久，失败直接抛出
        自身.串行化(标识,释放)

    def 获取或创建活控制器(自身,活会话:会话)->活控制器:
        '返回一个活会话的那一个生命周期控制器，需要时创建'
        既有控制器=自身.活表.get(活会话)
        if 既有控制器 is not None:
            return 既有控制器
        种子=list(活会话.events)#事件已不可变，共享同一批对象
        def 获取初始化():
            '初始化已在返回前做完'
            return None
        活=活控制器(自身.创建写后(活会话,获取初始化))
        自身.活表[活会话]=活#先挂上以免重入
        def 后台已创建():
            '串行 onCreated'
            return 自身.已创建时(活会话,种子)
        try:
            自身.串行化(活会话.header['id'],后台已创建)
        except BaseException as 错误:#留给之后的冲洗
            活.记下初始化失败(错误)
        return 活

    def 种子匹配已持久(自身,标识:str,种子:list,游标:int)->bool:
        '活会话的 seed 是否再现前 cursor 条已持久事件'
        if 游标==0:
            return True
        存储载荷=自身.后端.loadStored(标识)
        if 存储载荷 is None:
            return False
        会话头=存储载荷['meta']
        事件列表=存储载荷['events']
        存储契约工具.断言已存标识(标识,会话头)
        return 自身.种子覆盖前缀(种子,存储事件升级器(标识).快照(事件列表)[:游标])

    def 已创建时(自身,活会话:会话,种子:list):
        '在 session/created 上：把后端的内存状态同步到一个活 Session'
        标识=活会话.header['id']
        跟踪状态=自身.状态表.get(标识)

        #已经记过账：自己持有就返回，没人持有就认领并补上种子后缀
        if 跟踪状态 is not None:
            if 跟踪状态.由写主持有(活会话):
                return
            if 跟踪状态.无人持有():#无拥有方状态来自公开create()/load()
                自身._断言同工作目录(标识,跟踪状态.会话头,活会话.header)
                if not 自身.种子匹配已持久(标识,种子,跟踪状态.已落盘条数):
                    raise 持久化错误(f'会话 {标识!r} 已持久化 {跟踪状态.已落盘条数} 条事件，且与本次在线会话不匹配（id 碰撞）')
                跟踪状态.认领写主(活会话)
                后缀=种子[跟踪状态.已落盘条数:]
                if len(后缀)>0:
                    自身.追加核心(标识,后缀)
                return
            拥有方活=自身.活表.get(跟踪状态.写主)
            有在途写=拥有方活 is not None and 拥有方活.写入.有工作
            if (not 跟踪状态.是否已物化) and (not 有在途写):#真正废弃：未物化且无在途写
                del 自身.状态表[标识]
            else:
                raise 持久化错误(f'会话 {标识!r} 已绑定到本后端另一个在线会话（id 碰撞）')

        #磁盘上已有前缀就按活会话收养，否则惰性登记再写入种子
        存储载荷=自身.后端.loadStored(标识)
        if 存储载荷 is not None:
            自身.收养活前缀(活会话,种子,存储载荷)
            return
        会话头=调用配置工具.结构化克隆(活会话.header)
        自身.创建核心(会话头)
        新建状态=自身.状态表.get(标识)
        if 新建状态 is not None:
            新建状态.认领写主(活会话)
        if len(种子)>0:
            自身.追加核心(标识,种子)

    def _断言同工作目录(自身,标识:str,已存头:dict,活头:dict):
        '同一 id 在磁盘与内存里必须指向同一个工作目录，否则是 id 碰撞'
        已存目录=已存头.get('cwd')
        活目录=活头.get('cwd')
        if 已存目录!=活目录:
            raise 持久化错误(
                f'会话 {标识!r} 已在不同 cwd 持久化（已存: {已存目录}，在线: {活目录}）（id 碰撞）')

    def 收养活前缀(自身,活会话:会话,种子:list,原始载荷:dict):
        '把一份已存前缀收养为活会话的历史（HMR/重载）'
        会话头=原始载荷['meta']
        撕裂=原始载荷['撕裂标记'] if '撕裂标记' in 原始载荷 else None
        标识=活会话.header['id']
        存储契约工具.断言已存标识(标识,会话头)
        自身._断言同工作目录(标识,会话头,活会话.header)
        存储契约工具.断言版本(会话头,自身.产物位置(会话头))
        存储事件=存储事件升级器(标识).快照(原始载荷['events'])
        存储契约工具.校验词汇(会话头,存储事件,自身.产物位置(会话头))#只过词汇门，不收养
        if not 自身.种子覆盖前缀(种子,存储事件):
            raise 持久化错误(f'会话 {标识!r} 磁盘上已有持久化日志，且与本次在线会话不匹配（id 碰撞）')
        if 撕裂 is not None:
            自身.后端.commitRepair(会话头,撕裂,[])
        继承事件数=原始载荷['inheritedEventCount'] if 'inheritedEventCount' in 原始载荷 else 0
        状态=会话记账(调用配置工具.结构化克隆(会话头),len(存储事件),True,活会话,继承事件数=继承事件数)
        自身.状态表[标识]=状态
        后缀=种子[len(存储事件):]
        if len(后缀)>0:
            自身.追加核心(标识,后缀)

    def 冲洗(自身,活会话:会话):
        '排空写后控制器到静止。创建时记下的初始化错误在这里上抛'
        活=自身.获取或创建活控制器(活会话)
        活.写入.取消自动等待()
        初始化错误=活.初始化错误
        if 初始化错误 is not None:
            raise 初始化错误
        活.写入.排空()

    def 创建写后(自身,活会话:会话,就绪:可调用)->会话写后:
        '围绕初始化与 id 串行化构建一个包私有写控制器'
        def 写入批次(批次:list):
            '初始化完成后在调用线程串行追加活批次'
            def 后台追加活():
                '串行追加活批次'
                return 自身.追加活批次(活会话.header['id'],批次)
            就绪()
            return 自身.串行化(活会话.header['id'],后台追加活)
        def 报告后台失败(错误:BaseException):
            '警告并保留缓冲'
            自身._警告后台写入失败(活会话.id,错误)
        return 会话写后(自身.写批最大延迟毫秒,写入批次,报告后台失败)

    def _警告退役失败(自身,标识:str,错误:BaseException):
        '退役排空失败只警告，不打断拆除路径'
        自身.上下文.日志.警告(f'{自身.后端名()}: 会话 {标识!r} 退役失败: {错误}')

    def _警告后台写入失败(自身,标识:str,错误:BaseException):
        '后台写入失败时警告并保留缓冲，事件不丢'
        自身.上下文.日志.警告(f'{自身.后端名()}: 会话 {标识!r} 的后台写入失败（已保留缓冲事件）: {错误}')

    def 追加活批次(自身,标识:str,批次:list):
        '在过滤掉初始化已经存过的事件之后，追加一份控制器拥有的前缀'
        状态=自身.状态表.get(标识)
        游标=0 if 状态 is None else 状态.已落盘条数
        新鲜=[事件 for 事件 in 批次 if 事件.序号>=游标]
        自身.追加核心(标识,新鲜)
