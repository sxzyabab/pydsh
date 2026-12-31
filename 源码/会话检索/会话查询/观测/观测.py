'活优先会话观察：history/follow 与冷探测共用'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类#冷读缓存条目
lazy from ....会话.会话持久化 import 会话持久化未找到错误
lazy from ..异常 import 会话查询错误,会话已损坏,会话持久化失败,会话来源冲突
lazy from .配置 import 会话查询默认准备会话缓存大小#默认缓存
lazy from ..读取.语料库 import 会话语料库#未找到与错误消息
lazy from ..读取.冷读 import 冷读工具#句柄冷读 + 中断闭合
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....内核.会话 import 会话
    from ..读取.语料库 import 会话语料库 as 会话语料库类型
    from ..读取.冷读 import 逻辑源

__all__=['会话观测','会话观测读取器']#仅中文公开名


@数据类
class 冷读条目:
    '已准备会话在 LRU 里的一份记账'
    持久化身份:object
    修订:str
    会话:object
    事件:tuple
    引用数:int=0


class 会话观测:
    '一次精确不可变会话切口'

    def __init__(自身,来源:str,头:dict,继承事件数:int,事件列表:tuple|list,游标:int,投影:dict|None=None,修订:str|None=None,保留工厂:可调用|None=None,关闭器:可调用|None=None):
        '记下切口字段'
        自身.来源=来源
        自身.会话头=头
        自身.继承事件数=继承事件数
        自身._事件列表=事件列表
        自身.游标=游标
        自身.投影=投影
        自身.修订=修订
        自身._保留工厂=保留工厂
        自身._关闭器=关闭器
        自身._已关闭=False

    @property
    def 事件(自身)->tuple|list:
        '切口事件前缀'
        return 自身._事件列表

    def 保留(自身)->会话观测:
        '为另一所有者再租一份'
        if 自身._已关闭:
            标识=自身.会话头['id'] if 'id' in 自身.会话头 else None
            raise RuntimeError('会话观察「'+str(标识)+'」已释放')
        # 没有保留工厂时交出一份不再持有关闭器的副本
        if 自身._保留工厂 is None:
            return 会话观测(
                自身.来源,自身.会话头,自身.继承事件数,自身._事件列表,自身.游标,
                自身.投影,自身.修订,None,None,
            )
        return 自身._保留工厂()

    def 关闭(自身):
        '释放租约'
        if 自身._已关闭:
            return
        自身._已关闭=True
        if 自身._关闭器 is not None:
            自身._关闭器()

    def __enter__(自身)->会话观测:
        '上下文管理'
        return 自身

    def __exit__(自身,类型:object,异常值:object,回溯:object)->bool:
        '退出时关闭'
        自身.关闭()
        return False#不吞掉这次异常


class 会话观测读取器:
    '构建点观察；冷路径按修订钉住 prepared LRU'

    def __init__(自身,上下文:上下文,语料库:会话语料库类型,缓存容量:int|None=None):
        '保存上下文、语料与缓存容量'
        自身._上下文=上下文
        自身._语料库=语料库
        自身._缓存容量=会话查询默认准备会话缓存大小 if 缓存容量 is None else 缓存容量
        # 字典插入序当 LRU，删掉再放回末尾才算最近使用
        自身._缓存={}

    def 读(自身,会话标识:str,选项:dict|None=None)->会话观测:
        '观察一个活优先会话。选项为 dict'
        if 选项 is None:
            选项={}
        信号=选项['signal'] if 'signal' in 选项 else None
        投影模式=选项['projectionMode'] if 'projectionMode' in 选项 else 'all'
        # 活会话优先；准备冷会话时若被挂上，就改走活路径或整轮重试
        while True:
            活会话=自身._上下文.sessions.获取(会话标识)
            if 活会话 is not None:
                return 自身._活(活会话,投影模式)
            持久化=自身._上下文.获取服务('sessionPersistence')
            if 持久化 is None:
                raise 会话语料库.未找到(会话标识)
            快照=自身._统计源(持久化,会话标识,信号)
            挂上=自身._上下文.sessions.获取(会话标识)
            if 挂上 is not None:
                return 自身._活(挂上,投影模式)
            条目=自身._缓存条目(持久化.identity,会话标识,快照['revision'])
            if 条目 is None:
                加载结果=自身._加载源(持久化,会话标识,信号)
                挂上=自身._上下文.sessions.获取(会话标识)
                if 挂上 is not None:
                    return 自身._活(挂上,投影模式)
                会话=自身._准备(会话标识,加载结果)
                if 会话 is None:
                    continue
                条目=冷读条目(持久化.identity,快照['revision'],会话,tuple(加载结果.事件))
                自身._入库(会话标识,条目)
            try:
                投影=None if 投影模式=='none' else 自身._准备投影(条目)
            except BaseException as 错误:
                raise 会话已损坏(
                    '投影会话「'+str(会话标识)+'」失败：'+str(错误),
                    原因=错误,
                )
            return 自身._准备租约(会话标识,条目,投影)

    def _准备(自身,会话标识:str,加载结果:逻辑源)->会话|None:
        '把冷读结果装成一份未发布会话；被别的路径抢先时返回 None 让调用方重试'
        准备项={
            'seed':list(加载结果.事件),
            'meta':dict(加载结果.会话头),
            'inheritedEventCount':加载结果.继承事件数,
        }
        if 加载结果.事件状态 is not None:
            准备项['eventState']=加载结果.事件状态
        try:
            return 自身._上下文.sessions.准备(会话标识,准备项)
        except BaseException as 错误:
            if 自身._上下文.sessions.获取(会话标识) is not None:
                return None
            raise 会话已损坏(
                '已存储的会话「'+str(会话标识)+'」已损坏：'+str(错误),
                原因=错误,
            )

    def _统计源(自身,持久化:object,会话标识:str,信号:object)->dict:
        '轻量修订观察；映射缺席与后端失败'
        try:
            快照=持久化.观察(会话标识,{'signal':信号} if 信号 is not None else None)
        except BaseException as 错误:
            raise 会话观测读取器._映射持久失败(会话标识,错误)
        if 快照 is None:
            raise 会话语料库.未找到(会话标识)
        if 快照['header']['id']!=会话标识:
            raise 会话来源冲突(
                '会话持久化为「'+str(会话标识)+'」返回了「'+str(快照['header']['id'])+'」',
            )
        return 快照

    def _加载源(自身,持久化:object,会话标识:str,信号:object)->逻辑源:
        '完整平衡冷日志（已存 + 中断末回合内存闭合）'
        try:
            return 冷读工具.读取(持久化,会话标识,信号)
        except 会话查询错误:
            # 已经是查询错误就不再包一层
            raise
        except BaseException as 错误:
            raise 会话观测读取器._映射持久失败(会话标识,错误)

    def _缓存条目(自身,持久化身份:object,会话标识:str,修订:str|None)->冷读条目|None:
        '仍有效的缓存条目并标为最近使用'
        条目=自身._缓存.get(会话标识)
        if 条目 is None:
            return None
        if 条目.持久化身份 is not 持久化身份:
            return None
        if 修订 is not None and 条目.修订!=修订:
            return None
        # 删后重插，插入序才把这一条当成最近使用
        del 自身._缓存[会话标识]
        自身._缓存[会话标识]=条目
        return 条目

    def _入库(自身,会话标识:str,条目:冷读条目):
        '插入或替换，再驱逐超容量'
        自身._缓存.pop(会话标识,None)
        自身._缓存[会话标识]=条目
        自身._驱逐超容量(条目)

    def _驱逐超容量(自身,保留:冷读条目|None=None):
        '驱逐最旧未钉条目直至合容量'
        if len(自身._缓存)<=自身._缓存容量:
            return
        for 标识 in list(自身._缓存.keys()):
            候选=自身._缓存[标识]
            if 候选 is 保留 or 候选.引用数>0:
                continue
            del 自身._缓存[标识]
            if len(自身._缓存)<=自身._缓存容量:
                return

    def _准备租约(自身,会话标识:str,条目:冷读条目,投影:dict|None)->会话观测:
        '在缓存条目上构建可处置租约'
        条目.引用数+=1

        def 租约()->会话观测:
            '新租约'
            已处置=False

            def 保留()->会话观测:
                '再钉'
                if 已处置:
                    raise RuntimeError('会话观察「'+str(会话标识)+'」已释放')
                条目.引用数+=1
                return 租约()

            def 关闭():
                '解钉'
                nonlocal 已处置
                if 已处置:
                    return
                已处置=True
                条目.引用数-=1
                if 条目.引用数==0:
                    自身._驱逐超容量()

            事件列表=条目.事件
            游标=事件列表[-1].序号 if len(事件列表)>0 else -1
            return 会话观测(
                'prepared',条目.会话.header,条目.会话.inheritedEventCount,
                事件列表,游标,投影,条目.修订,保留,关闭,
            )

        return 租约()

    def _活(自身,会话:会话,投影模式:str)->会话观测:
        '活会话切口'
        序号=会话.seq
        事件列表=list(会话.snapshotEvents(0,序号))
        游标=-1 if 序号==0 else 序号-1
        投影=None
        if 投影模式!='none':
            注册表=自身._上下文.获取服务('sessionProjections')
            if 注册表 is not None:
                快照=注册表.快照(会话)
                if 快照 is not None:
                    投影={'asOfSeq':快照['asOfSeq'],'values':快照['values']}
        return 会话观测(
            'live',会话.header,会话.inheritedEventCount,
            事件列表,游标,投影,None,None,None,
        )

    def _准备投影(自身,条目:冷读条目)->dict|None:
        '准备投影：优先投影缓存注水'
        注册表=自身._上下文.获取服务('sessionProjections')
        if 注册表 is None:
            return None
        缓存=自身._上下文.获取服务('sessionProjectionCache')
        if 缓存 is None:
            return 注册表.注水(条目.会话,{},条目.事件,0)
        return 缓存.注水预备(条目.会话,条目.事件)

    @staticmethod
    def _映射持久失败(会话标识:str,错误:BaseException)->BaseException:
        '映射持久化失败到查询分类'
        名=getattr(错误,'name',None) or type(错误).__name__
        if isinstance(错误,会话持久化未找到错误) or 名 in ('SessionPersistenceNotFoundError','会话持久化未找到错误'):
            return 会话语料库.未找到(会话标识)
        if 'Corrupt' in str(名) or '损坏' in str(名):
            return 会话已损坏(
                '已存储的会话「'+str(会话标识)+'」已损坏：'+str(错误),
                原因=错误,
            )
        return 会话持久化失败(
            '观察会话「'+str(会话标识)+'」失败：'+str(错误),
            原因=错误,
        )
