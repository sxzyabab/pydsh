'JSONL 提供方的会话句柄与写者登记。句柄只做文件读写，已落盘条数由协调器的记账唯一持有'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy import threading#句柄写锁
lazy from dataclasses import dataclass as 数据类
lazy from ....基础设施.通用工具 import 重载运算符#运算符重载
lazy from ...会话持久化 import 修订工具
lazy from ...会话持久化 import 存储契约工具
lazy from ...会话持久化 import (
    会话已存在错误,
    会话已有写主错误,
    会话只读错误,
    会话句柄已关闭错误,
    会话持久化未找到错误,
)
if 仅类型检查:
    from .租约 import 会话写租约

__all__=[
    'jsonl会话句柄','jsonl写者登记','句柄状态',
]


@数据类
class 句柄状态:
    '''一份句柄打开时发现的物理事实。

    继承事件数在打开时定下；撕裂截断点与恢复尾在首次追加前消费掉并置空，
    预热源在当代发布或首次追加后丢弃。
    '''
    继承事件数:int
    已物化:bool=False
    撕裂截断点:int|None=None
    恢复尾:list|None=None
    预热源:dict|None=None


class jsonl会话句柄:
    '一条通向已存会话的打开通道：读切片、追加批次、刷盘、关闭。不记已落盘条数'
    def __init__(自身,存储:object,标识:str,会话头:dict,访问:str,状态:句柄状态,租约:会话写租约|None=None):
        '记下存储面、身份、访问、打开时事实与可选租约'
        自身._存储=存储
        自身.id=标识
        自身.header=会话头
        自身.access=访问
        自身.状态=状态
        自身._租约=租约
        自身._写锁=threading.Lock()#同一句柄的读改写互斥
        自身._关闭中=None
        自身.观察长度=0

    @property
    def inheritedEventCount(自身)->int:
        '与日志一并存储的精确 fork 继承前缀长度'
        return 自身.状态.继承事件数

    def 读取事件切片(自身,偏移:int=0,长度:int|None=None,选项:dict|None=None)->dict:
        '读取合法连续逻辑日志的一段'
        自身._断言打开('read')

        #偏移和长度必须是非负整数，长度缺省表示读到末尾
        if not isinstance(偏移,int) or isinstance(偏移,bool) or 偏移<0:
            raise TypeError(f'读取偏移必须是非负整数，实际得到 {偏移}')
        if 长度 is not None and (not isinstance(长度,int) or isinstance(长度,bool) or 长度<0):
            raise TypeError(f'读取长度必须是非负整数，实际得到 {长度}')
        信号=选项.get('signal') if 选项 else None
        预热=自身.状态.预热源

        #还拿着预热源时，写句柄一直用它；读句柄等到当代发布再丢掉
        if 预热 is not None:
            if 自身.access=='write':
                结果=自身._读取预热(预热,偏移,长度)
            else:
                当代路径=自身._存储.解析当代日志(自身.id,信号)
                if 当代路径 is None:
                    结果=自身._读取预热(预热,偏移,长度)
                else:
                    自身.状态.预热源=None#当代已发布，预热前缀不再需要
                    结果=自身._读取当代(当代路径,偏移,长度,信号)
        elif 自身.access=='write' and not 自身.状态.已物化:
            结果={'eventState':'detached','events':[]}
        else:
            当代路径=自身._存储.解析当代日志(自身.id,信号)
            if 当代路径 is not None:
                结果=自身._读取当代(当代路径,偏移,长度,信号)
            elif 自身._存储.有挂起会话(自身.id):
                结果={'eventState':'detached','events':[]}
            else:
                raise 会话持久化未找到错误(自身.id)
        return 结果

    def _读取预热(自身,源:dict,偏移:int,长度:int|None)->dict:
        '从本句柄保留的已准备历史前缀读取'
        自身.观察长度=max(自身.观察长度,len(源['events']))
        事件列表=源['events'][偏移:] if 长度 is None else 源['events'][偏移:偏移+长度]
        return {'eventState':源['eventState'],'events':事件列表}

    def _读取当代(自身,路径:str,偏移:int,长度:int|None,信号:object=None)->dict:
        '读当代物理代并强制单调视图'
        源=自身._存储.读取已存日志(路径,自身.id,信号)
        if len(源['events'])<自身.观察长度:#日志变短说明被截断，不能再当单调视图
            raise RuntimeError(
                f'会话 "{自身.id}"：已存日志缩短到先前观察过的前缀之下'
                f'（{len(源["events"])} < {自身.观察长度}）')
        自身.观察长度=len(源['events'])
        事件列表=源['events'][偏移:] if 长度 is None else 源['events'][偏移:偏移+长度]
        return {'eventState':源['eventState'],'events':事件列表}

    @重载运算符('r>>')
    def 追加(自身,事件列表:list,选项:dict|None=None):
        '耐久追加连续批次。连续性由协调器按它记的游标判断'
        自身._断言打开('append')
        批次=存储契约工具.物化追加批(事件列表)
        if len(批次)==0:
            return
        with 自身._写锁:#与同句柄其它变更互斥
            自身._确保租约()#首次写前取租约
            自身._修复撕裂尾()#首次写前修物理损伤
            自身._存储.经协调器追加(自身,批次)#交给协调器记游标并落盘

    def 刷盘(自身,选项:dict|None=None):
        '耐久屏障；尚未落盘时物化仅头产物'
        def 链上刷盘():
            '刷盘实现'
            if 自身.access!='write':
                raise 会话只读错误(自身.id,'flush')
            if 自身.状态.已物化:
                return
            自身._确保租约()
            自身._存储.持久化头(自身.header,自身.状态.继承事件数)
            自身.状态.已物化=True
        return 自身._运行('flush',链上刷盘)

    def __enter__(自身)->jsonl会话句柄:
        '进入 with 块，交回句柄本身'
        return 自身

    def __exit__(自身,异常类型:object,异常:object,回溯:object)->bool:
        '离开 with 块时关闭句柄，不吞掉原异常'
        自身.关闭()
        return False

    def 关闭(自身):
        '释放句柄：释租并注销后端簿记。幂等'
        if 自身._关闭中 is not None:
            return 自身._关闭中
        完成=threading.Event()
        失败=None

        def 执行关闭():
            '释租与释放簿记'
            nonlocal 失败
            失败列表=[]
            try:
                if 自身._租约 is not None:
                    自身._租约.释放()
            except Exception as 释错:
                失败列表.append(释错)
            try:
                自身._存储.释放句柄(自身,自身.状态.已物化)
            except Exception as 簿错:
                失败列表.append(簿错)
            if len(失败列表)>1:
                失败=ExceptionGroup(f'会话 "{自身.id}"：关闭时未能释放写锁',失败列表)
            elif len(失败列表)==1:
                失败=失败列表[0]
            完成.set()

        自身._关闭中=完成
        执行关闭()
        if 失败 is not None:
            raise 失败

    def _修复撕裂尾(自身):
        '首次写入前截断撕裂尾，并把恢复出的完整记录先补写下去'
        截断点=自身.状态.撕裂截断点
        if 截断点 is not None:
            自身._存储.截断撕裂尾(自身.header,截断点)
            自身.状态.撕裂截断点=None
        if 自身.状态.恢复尾:
            尾=自身.状态.恢复尾
            自身.状态.恢复尾=None
            自身._存储.写恢复尾(自身,尾)

    def _确保租约(自身):
        '首次耐久写前持有跨进程写锁'
        if 自身._租约 is None:
            自身._租约=自身._存储.取得写租约(自身.header)

    def _运行(自身,操作名:str,操作:可调用)->object:
        '公开变更操作；取锁前后各断言一次打开'
        自身._断言打开(操作名)
        with 自身._写锁:#同句柄的变更彼此串行
            自身._断言打开(操作名)#等锁期间可能已被关闭
            return 操作()#失败直接抛出

    def _断言打开(自身,操作:str):
        '已关闭拒绝'
        if 自身._关闭中 is not None:
            raise 会话句柄已关闭错误(自身.id,操作)


@数据类(frozen=True)
class 挂起会话:
    '已创建但尚未物化的会话'
    会话头:dict#落盘会话头属于线协议值
    修订:object
    继承事件数:int


class jsonl写者登记:
    '每会话 id 单一活跃写者，以及已创建但未物化的挂起会话'
    def __init__(自身,名:str):
        '记下后端标签'
        自身.name=名
        自身._写者={}#id -> 句柄|None
        自身._挂起={}#id -> 挂起会话
        自身._计数=0#修订计数

    def 登记已创建(自身,会话头:dict,继承事件数:int):
        '声明写所有权并记录挂起未物化会话'
        if 会话头['id'] in 自身._写者:
            raise 会话已存在错误(会话头['id'])
        自身._写者[会话头['id']]=None
        自身._计数+=1
        自身._挂起[会话头['id']]=挂起会话(
            会话头,
            修订工具.会话持久化修订(f'memory:{自身.name}:{自身._计数}'),
            继承事件数,
        )

    def 声明写(自身,标识:str):
        '为已有会话声明写所有权'
        if 标识 in 自身._写者:
            raise 会话已有写主错误(标识)
        自身._写者[标识]=None

    def 释放声明(自身,标识:str):
        '回滚失败的写打开'
        自身._写者.pop(标识,None)

    def 挂起项(自身,标识:str)->挂起会话|None:
        '已创建但未物化会话的挂起条目'
        return 自身._挂起.get(标识)

    def 有挂起(自身,标识:str)->bool:
        '本进程是否仍跟踪挂起会话'
        return 标识 in 自身._挂起

    def 挂起条目(自身)->object:
        '迭代挂起会话'
        return 自身._挂起.items()

    def 已物化(自身,标识:str):
        '耐久物化后丢弃挂起'
        自身._挂起.pop(标识,None)

    def 收养(自身,句柄:jsonl会话句柄)->jsonl会话句柄:
        '登记写句柄占用该会话的写者位'
        if 句柄.access=='write':
            自身._写者[句柄.id]=句柄
        return 句柄

    def 释放(自身,句柄:jsonl会话句柄,已物化:bool):
        '关闭时释放簿记'
        if 句柄.access!='write':#读句柄不占写者位
            return
        自身._写者.pop(句柄.id,None)
        if not 已物化:
            自身._挂起.pop(句柄.id,None)
