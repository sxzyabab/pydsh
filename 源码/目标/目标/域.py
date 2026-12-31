'目标域的宿主侧词汇：持久变更、消息归因、回放结果与实时通知'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ...工具.值 import 解析数据类,字段,字段要求工具
lazy from .运行时 import 目标变更版本
lazy from .类型 import (
    目标快照,
    目标引用,
    目标视图,
    活跃阶段,
    暂停阶段,
    阻塞阶段,
    完成阶段,
)
lazy from .异常 import 目标折叠错误

################################ 目标操作 ################################
@数据类(frozen=True)
class 目标操作:
    '记入持久源变更的目标状态动词'
    线上值=''
    迁移源=None
    迁移目标=None

    @classmethod
    def 从线上(类,值:object)->目标操作:
        '把持久载荷里的操作名收成变体；未知操作直接失败'
        try:
            return 字段要求工具.解析联合(创建目标操作|编辑目标操作|暂停目标操作|恢复目标操作|完成目标操作|阻塞目标操作|清除目标操作,值,目标折叠错误,'operation')
        except 目标折叠错误:
            raise 目标折叠错误(f'目标变更的 operation 无效：{值}') from None


@数据类(frozen=True)
class 创建目标操作(目标操作):
    '新建一个目标'
    线上值='create'


@数据类(frozen=True)
class 编辑目标操作(目标操作):
    '改陈述或轮次上限，不动阶段'
    线上值='edit'


@数据类(frozen=True)
class 暂停目标操作(目标操作):
    '暂停活跃目标'
    线上值='pause'
    迁移源=(活跃阶段,)
    迁移目标=暂停阶段


@数据类(frozen=True)
class 恢复目标操作(目标操作):
    '恢复已停止的目标'
    线上值='resume'
    迁移源=(活跃阶段,暂停阶段,阻塞阶段)
    迁移目标=活跃阶段


@数据类(frozen=True)
class 完成目标操作(目标操作):
    '把目标标为完成'
    线上值='complete'
    迁移源=(活跃阶段,暂停阶段,阻塞阶段)
    迁移目标=完成阶段


@数据类(frozen=True)
class 阻塞目标操作(目标操作):
    '把目标标为阻塞'
    线上值='block'
    迁移源=(活跃阶段,)
    迁移目标=阻塞阶段


@数据类(frozen=True)
class 清除目标操作(目标操作):
    '清掉当前目标，留一条墓碑'
    线上值='clear'


################################ 持久变更 ################################
@数据类(frozen=True)
class 目标变更:
    '一条持久 goal/change 载荷。两个变体各自负责键集、校验与引用'

    @classmethod
    def 从原始(类,变更记录:object)->目标变更|None:
        '解码自称目标变更的值。不是本事件则返回空；是本事件但畸形则失败'
        if (not isinstance(变更记录,dict)) or ('kind' not in 变更记录) or 变更记录['kind']!='goal/change':
            return None
        版本=变更记录['version'] if 'version' in 变更记录 else None
        if 版本!=目标变更版本:
            raise 目标折叠错误(f'不支持的目标变更版本 {版本}')
        操作=目标操作.从线上(变更记录['operation'] if 'operation' in 变更记录 else None)
        if isinstance(操作,清除目标操作):
            return 清除变更.解析(变更记录)
        return 快照变更.解析(变更记录)


@解析数据类(错误=目标折叠错误)
class 快照变更(目标变更):
    '由持久 goal/change 事件提交的整快照目标变更'
    操作:创建目标操作|编辑目标操作|暂停目标操作|恢复目标操作|完成目标操作|阻塞目标操作=字段(键名='operation')
    快照:目标快照=字段(键名='goal')
    已接纳轮次:int=字段(键名='roundsStarted',最小值=0)
    创建于:int=字段(键名='createdAt',最小值=0)
    变更于:int=字段(键名='updatedAt',最小值=0)
    种类:str=字段(键名='kind',固定为='goal/change')
    版本:int=字段(键名='version',固定为=目标变更版本)

    def __post_init__(自身):
        '更新不能早于创建'
        if 自身.变更于<自身.创建于:
            raise 目标折叠错误('目标变更的 updatedAt 不能早于 createdAt')

    def 引用(自身)->目标引用:
        '快照自己的标识与修订'
        return 目标引用(自身.快照.标识,自身.快照.修订)


@解析数据类(错误=目标折叠错误)
class 清除变更(目标变更):
    '当前目标被清除时保留的墓碑'
    墓碑:目标引用=字段(键名='cleared')
    清除于:int=字段(键名='clearedAt',最小值=0)
    操作:创建目标操作|编辑目标操作|暂停目标操作|恢复目标操作|完成目标操作|阻塞目标操作|清除目标操作=字段(键名='operation',固定为=清除目标操作())
    种类:str=字段(键名='kind',固定为='goal/change')
    版本:int=字段(键名='version',固定为=目标变更版本)

    def 引用(自身)->目标引用:
        '墓碑就是清除后的修订身份'
        return 自身.墓碑


################################ 其余值 ################################
@解析数据类(错误=目标折叠错误)
class 目标消息来源:
    '已接纳续跑轮次的消息归因'
    标识:str=字段(键名='goalId',最小长度=1)
    修订:int=字段(键名='revision',最小值=1)
    轮次:int=字段(键名='round',最小值=1)

    @classmethod
    def 从原始(类,来源:object)->目标消息来源|None:
        '把消息来源收成目标轮次来源。其它来源返回空'
        if 来源 is None:
            return None
        种类=来源['kind'] if 'kind' in 来源 else None
        if 种类!='goal':
            return None
        try:
            return 类.解析({
                'goalId':来源['goalId'] if 'goalId' in 来源 else None,
                'revision':来源['revision'] if 'revision' in 来源 else None,
                'round':来源['round'] if 'round' in 来源 else None,
            })
        except 目标折叠错误:
            raise 目标折叠错误('目标消息来源无效') from None


@解析数据类(错误=目标折叠错误)
class 目标折叠结果:
    '持久目标事实的纯回放结果，不含进程内武装'
    已接纳轮次:int=字段(键名='roundsStarted',最小值=0)
    快照:目标快照|None=字段(键名='goal',默认值=None)
    创建于:int|None=字段(键名='createdAt',最小值=0,默认值=None)
    变更于:int|None=字段(键名='updatedAt',最小值=0,默认值=None)
    最近引用:目标引用|None=字段(键名='lastRef',默认值=None)


@解析数据类(错误=目标折叠错误)
class 目标已变更:
    '一次持久目标变更提交后的实时通知'
    操作:创建目标操作|编辑目标操作|暂停目标操作|恢复目标操作|完成目标操作|阻塞目标操作|清除目标操作=字段(键名='operation')
    引用:目标引用=字段(键名='ref')
    视图:目标视图|None=字段(键名='goal',默认值=None)