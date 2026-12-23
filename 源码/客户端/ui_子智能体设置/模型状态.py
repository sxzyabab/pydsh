'subagent-model-selection-settings 命名空间的模型选择草稿、模型目录与投影'
from __future__ import annotations
from dataclasses import dataclass
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from ..ui_模型选择 import 代际目录
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '模型宿主变了','模型草稿变了',
    '模型选择命名空间','模型目录状态','模型路由','目录模型','目录分组','模型目录快照',
    '模型候选投影','模型选择投影','模型草稿态','子智能体模型选择存储',
]

模型选择命名空间='subagent-model-selection-settings'
模型宿主变了='subagent-settings/models/changed'#模型存储每次写宿主快照后广播
模型草稿变了='subagent-settings/models-draft/changed'#模型存储每次写草稿态后广播


class 模型目录状态:
    '模型目录的四种状态。界面只按这四个值分支'
    空闲='空闲'
    加载中='加载中'
    就绪='就绪'
    失败='失败'


@dataclass(frozen=True)
class 模型路由:
    '一条精确路由：提供方与模型。草稿与候选共用'
    提供方:str
    模型:str

    def 取键(自身)->str:
        '一条路由的查找键。调用方只拿它查找，不拆开'
        return 自身.提供方+'\0'+自身.模型

    @staticmethod
    def 是同一路由集(左路由:tuple,右路由:tuple)->bool:
        '两个路由集合是否相同，不看顺序'
        if len(左路由)!=len(右路由):
            return False
        右侧键集=set(路由.取键() for 路由 in 右路由)
        for 路由 in 左路由:
            if 路由.取键() not in 右侧键集:
                return False
        return True


@dataclass(frozen=True)
class 目录模型:
    '模型目录里的一条模型。本页只用标识与显示名'
    标识:str
    名称:str


@dataclass(frozen=True)
class 目录分组:
    '按提供方分组的模型目录条目'
    标识:str
    名称:str
    模型列:tuple


@dataclass(frozen=True)
class 模型目录快照:
    '一次读回的模型目录：按提供方分组的分组列与有没有提供方失败'
    分组列:tuple
    部分失败:bool

    @classmethod
    def 从名录(类,名录:dict)->模型目录快照:
        '把 构建模型名录 交回的字典收成目录。名录形状由 ui_模型选择 定，本包只读 groups 与 failures'
        分组列=[]
        for 分组 in 名录['groups']:
            模型列=[]
            for 模型 in 分组['models']:
                模型列.append(目录模型(标识=模型['id'],名称=模型['name']))
            分组列.append(目录分组(
                标识=分组['id'],
                名称=分组['name'],
                模型列=tuple(模型列),
            ))
        return 类(分组列=tuple(分组列),部分失败=len(名录['failures'])>0)

    def 清部分失败(自身)->模型目录快照:
        '只把部分失败标记清掉，已读回的分组留着。重读期间候选行照旧显示'
        return 模型目录快照(分组列=自身.分组列,部分失败=False)

    def 清空(自身)->模型目录快照:
        '连接换代后整份作废，连已读回的分组一起丢'
        return 模型目录快照(分组列=(),部分失败=False)


@dataclass(frozen=True)
class 模型候选投影:
    '一条精确路由的展示态：查找键、路由、显示名、是否已选、是否可用'
    键名:str
    路由:模型路由
    提供方名:str
    模型名:str
    已选:bool
    可用:bool


@dataclass(frozen=True)
class 模型选择投影:
    '模型选择节的宿主快照：宿主态、开关、候选、目录与冲突。不含草稿变化标记'
    可用:bool
    可写:bool
    保存中:bool
    保存失败:bool
    开启:bool
    候选:tuple
    目录状态:str
    目录部分失败:bool
    有冲突:bool

    def 是选择非法(自身)->bool:
        '开着却一个模型都没选。它只由投影算出来，谁读都一样'
        if 自身.开启 is not True:
            return False
        for 候选 in 自身.候选:
            if 候选.已选:
                return False
        return True


@dataclass(frozen=True)
class 模型草稿态:
    '模型选择节的草稿态：有没有改动。只给保存底栏订阅'
    有改动:bool


@dataclass
class 子智能体模型选择存储:
    'subagent-model-selection-settings 的唯一所有者。两份快照与草稿都由它的方法读写'
    作用域:object
    上下文:object
    目录:模型目录快照
    目录状态:str
    草稿开启:bool|None
    草稿路由:tuple|None
    草稿修订:int|None
    保存中:bool
    保存失败:bool
    冲突:bool
    已拆除:bool
    保存代:int
    目录代:int
    宿主快照:模型选择投影|None
    草稿快照:模型草稿态|None
    退订:可调用|None

    @classmethod
    def 新建(类,作用域:object,上下文:上下文)->子智能体模型选择存储:
        '建草稿与投影两份快照，订阅作用域；开着且目录空闲时先读一次'
        存储=类(
            作用域=作用域,
            上下文=上下文,
            目录=模型目录快照(分组列=(),部分失败=False),
            目录状态=模型目录状态.空闲,
            草稿开启=None,
            草稿路由=None,
            草稿修订=None,
            保存中=False,
            保存失败=False,
            冲突=False,
            已拆除=False,
            保存代=0,
            目录代=0,
            宿主快照=None,
            草稿快照=None,
            退订=None,
        )
        存储.写投影()

        def 作用域变化通知():
            '作用域发布了就按新快照重算'
            存储.作用域变化时()
        存储.退订=存储.上下文.configForms.订变化(作用域变化通知)
        if 存储.是模型开启() and 存储.目录状态==模型目录状态.空闲:
            存储.读模型目录()
        return 存储

    def 读宿主投影(自身)->模型选择投影|None:
        '当前宿主快照。两次变化之间是同一个对象'
        return 自身.宿主快照

    def 读草稿态(自身)->模型草稿态|None:
        '当前草稿态。两次变化之间是同一个对象'
        return 自身.草稿快照

    def 取当前路由(自身)->tuple:
        '生效设置里的路由副本，转成模型路由。还没有值时是空表'
        取值=自身.作用域.已接受值()
        if 取值 is None:
            return ()
        路由列=[]
        for 路由 in 取值['allowedModels']:
            路由列.append(模型路由(提供方=路由['provider'],模型=路由['model']))
        return tuple(路由列)

    def 是当前开启(自身)->bool:
        '生效设置里的开关。还没有值或没有该键时视为关闭'
        取值=自身.作用域.已接受值()
        if 取值 is None:
            return False
        开启=取值.get('enabled')
        if 开启 is None:
            return False
        return 开启

    def 是模型开启(自身)->bool:
        '草稿开关优先，否则用生效开关'
        if 自身.草稿开启 is not None:
            return 自身.草稿开启
        return 自身.是当前开启()

    def 建草稿(自身)->tuple:
        '第一次编辑时把生效值拷进草稿并钉住修订，返回草稿路由表'
        if 自身.草稿路由 is None:
            快照=自身.作用域.读描述()
            取值=快照['value']
            if 取值 is None:
                自身.草稿开启=False
                路由列=[]
            else:
                开启=取值.get('enabled')
                自身.草稿开启=False if 开启 is None else 开启
                路由列=取值['allowedModels']
            草稿=[]
            for 路由 in 路由列:
                草稿.append(模型路由(提供方=路由['provider'],模型=路由['model']))
            自身.草稿路由=tuple(草稿)
            自身.草稿修订=快照['revision']
        return 自身.草稿路由

    def 清草稿(自身):
        '丢掉草稿、失败与冲突；已拆除时什么都不做。改完必须写投影，否则离开页面再回来还是旧草稿'
        if 自身.已拆除:
            return
        自身.草稿开启=None
        自身.草稿路由=None
        自身.草稿修订=None
        自身.保存失败=False
        自身.冲突=False
        自身.写投影()

    def 取模型候选(自身)->tuple:
        '活目录叠上草稿仍要保留的路由。目录里没有的已存路由标成不可用'
        保留=[]
        保留键=set()
        for 路由 in 自身.取当前路由():
            键名=路由.取键()
            if 键名 in 保留键:
                continue
            保留键.add(键名)
            保留.append(路由)
        if 自身.草稿路由 is not None:
            for 路由 in 自身.草稿路由:
                键名=路由.取键()
                if 键名 in 保留键:
                    continue
                保留键.add(键名)
                保留.append(路由)
        #已选集合跟草稿走。没有草稿时跟宿主当前路由
        来源=自身.取当前路由() if 自身.草稿路由 is None else 自身.草稿路由
        已选=set(路由.取键() for 路由 in 来源)
        候选=[]
        目录键=set()
        for 分组 in 自身.目录.分组列:
            for 模型 in 分组.模型列:
                路由=模型路由(提供方=分组.标识,模型=模型.标识)
                键名=路由.取键()
                目录键.add(键名)
                候选.append(模型候选投影(
                    键名=键名,
                    路由=路由,
                    提供方名=分组.名称,
                    模型名=模型.名称,
                    已选=键名 in 已选,
                    可用=True,
                ))
        for 路由 in 保留:
            键名=路由.取键()
            if 键名 in 目录键:
                continue
            候选.append(模型候选投影(
                键名=键名,
                路由=路由,
                提供方名=路由.提供方,
                模型名=路由.模型,
                已选=键名 in 已选,
                可用=False,
            ))
        return tuple(候选)

    def 取期望路由(自身)->tuple:
        '草稿或生效路由的副本。冻结值对象，直接交出同一个元组'
        来源=自身.取当前路由() if 自身.草稿路由 is None else 自身.草稿路由
        return 来源

    def 读模型目录(自身):
        '读一次模型目录。代际变了的应答丢掉；当前代际的任何异常都落到失败态并记日志'
        if 自身.已拆除 or 自身.目录状态==模型目录状态.加载中:
            return
        while True:
            if 自身.已拆除:
                return
            #代际在一次读取里可能被刷新推走；推走后若这一代还没人接手，就地重读，绝不留在加载中
            读取代=自身.目录代
            自身.目录状态=模型目录状态.加载中
            自身.目录=自身.目录.清部分失败()
            try:
                自身.写投影()
            except Exception as 错误:
                #写投影要走订阅者，订阅者抛异常时这一代就没人接手了；先落到失败态并补发一次，不许停在加载中
                自身.目录状态=模型目录状态.失败
                try:
                    自身.写投影()
                except Exception as 补发错误:
                    自身.上下文.日志.警告('ui-subagent-settings: 模型目录失败态补发失败',补发错误)
                自身.上下文.日志.警告('ui-subagent-settings: 模型目录状态写入失败',错误)
                raise
            try:
                名录=代际目录.构建模型名录(自身.上下文)
            except Exception as 错误:
                if 读取代==自身.目录代:
                    自身.上下文.日志.警告('ui-subagent-settings: 模型目录读取失败',错误)
                    自身.目录状态=模型目录状态.失败
                    自身.写投影()
                    return
                if 自身.目录状态!=模型目录状态.加载中:
                    return
                continue
            if 读取代!=自身.目录代:
                if 自身.目录状态!=模型目录状态.加载中:
                    return
                continue
            自身.目录=模型目录快照.从名录(名录)
            自身.目录状态=模型目录状态.就绪
            自身.写投影()
            return

    def 刷新模型目录(自身):
        '宿主模型输入变了就作废目录。开着就重读，关着只写投影'
        if 自身.已拆除:
            return
        自身.目录代+=1
        自身.目录状态=模型目录状态.空闲
        自身.目录=自身.目录.清部分失败()
        if 自身.是模型开启():
            自身.读模型目录()
        else:
            自身.写投影()

    def 清连接草稿(自身):
        '连接换代后丢掉草稿与目录，再按开关重读'
        if 自身.已拆除:
            return
        自身.保存代+=1
        自身.保存中=False
        自身.清草稿()
        自身.目录=自身.目录.清空()
        自身.刷新模型目录()

    def 设模型开启(自身,下一态:bool):
        '按开关传来的下一态暂存开启。开着且目录空闲时读目录'
        快照=自身.作用域.读描述()
        if 自身.已拆除 or 快照['status']!='ready' or not 快照['writable'] or 自身.保存中:
            return
        自身.建草稿()
        自身.草稿开启=下一态 is True
        自身.保存失败=False
        if 自身.草稿开启 and 自身.目录状态==模型目录状态.空闲:
            自身.读模型目录()
        else:
            自身.写投影()

    def 换模型路由(自身,键名:str):
        '暂存一条精确路由的允许或拒绝'
        快照=自身.作用域.读描述()
        if 自身.已拆除 or not 自身.是模型开启() or 自身.保存中 or not 快照['writable']:
            return
        命中=None
        for 候选 in 自身.取模型候选():
            if 候选.键名==键名:
                命中=候选
                break
        if 命中 is None:
            return
        草稿=自身.建草稿()
        剩余=[]
        已含=False
        for 路由 in 草稿:
            if 路由.取键()==键名:
                已含=True
                continue
            剩余.append(路由)
        if not 已含:
            剩余.append(命中.路由)
        自身.草稿路由=tuple(剩余)
        自身.保存失败=False
        自身.写投影()

    def 写设置(自身):
        '一次带修订栅栏的写入。落定后确认宿主是否收下；异常也落成保存失败，当前代际不会停在保存中'
        快照=自身.作用域.读描述()
        期望开启=自身.是模型开启()
        期望=自身.取期望路由()
        if 自身.已拆除 or 快照['status']!='ready' or not 快照['writable'] or 自身.保存中:
            return
        if 自身.是当前开启()==期望开启 and 模型路由.是同一路由集(自身.取当前路由(),期望):
            return
        if 期望开启 and len(期望)==0:
            return
        #修订对不上就标冲突，这一次不写
        if 自身.草稿路由 is not None and 快照['revision']!=自身.草稿修订:
            自身.冲突=True
            自身.写投影()
            return
        本次代=自身.保存代
        自身.保存中=True
        自身.保存失败=False
        自身.冲突=False
        自身.写投影()
        try:
            落地=自身.作用域.按路径改写([
                {'op':'set','path':['enabled'],'value':期望开启},
                {
                    'op':'set',
                    'path':['allowedModels'],
                    'value':[{'provider':路由.提供方,'model':路由.模型} for 路由 in 期望],
                },
            ],自身.草稿修订)
        except Exception as 错误:
            if 本次代==自身.保存代:
                自身.保存中=False
                自身.保存失败=True
                自身.写投影()
            自身.上下文.日志.警告('ui-subagent-settings: 模型选择写入失败',错误)
            return
        if 本次代!=自身.保存代:
            return
        落地=落地 and 自身.是当前开启()==期望开启
        落地=落地 and 模型路由.是同一路由集(自身.取当前路由(),期望)
        自身.保存中=False
        自身.保存失败=not 落地
        if 落地:
            自身.清草稿()
        自身.写投影()

    def 写投影(自身):
        '两份快照各写一次。与手上那份相等就不写不通知'
        宿主=自身.算宿主投影()
        if 自身.宿主快照!=宿主:
            自身.宿主快照=宿主
            自身.上下文.广播(模型宿主变了)
        草稿=自身.算草稿态()
        if 自身.草稿快照!=草稿:
            自身.草稿快照=草稿
            自身.上下文.广播(模型草稿变了)

    def 作用域变化时(自身):
        '修订越过草稿时清草稿或标冲突；开着且目录空闲时读目录；最后写投影'
        if 自身.已拆除:
            return
        if not 自身.保存中 and 自身.草稿路由 is not None:
            if 自身.作用域.读描述()['revision']!=自身.草稿修订:
                内容一致=(
                    自身.是当前开启()==自身.是模型开启()
                    and 模型路由.是同一路由集(自身.取当前路由(),自身.取期望路由())
                )
                if 内容一致:
                    自身.清草稿()
                else:
                    自身.冲突=True
        if 自身.是模型开启() and 自身.目录状态==模型目录状态.空闲:
            自身.读模型目录()
        自身.写投影()

    def 算宿主投影(自身)->模型选择投影:
        '把宿主态、开关、候选与目录折成宿主快照。整包里只算这一处'
        快照=自身.作用域.读描述()
        return 模型选择投影(
            可用=快照['status']=='ready',
            可写=bool(快照['writable']),
            保存中=自身.保存中,
            保存失败=自身.保存失败,
            开启=自身.是模型开启(),
            候选=自身.取模型候选(),
            目录状态=自身.目录状态,
            目录部分失败=自身.目录.部分失败,
            有冲突=自身.冲突,
        )

    def 算草稿态(自身)->模型草稿态:
        '草稿态。只有改动标记，刷新它不会碰勾选框'
        当前=自身.取当前路由()
        期望=自身.取期望路由()
        return 模型草稿态(
            有改动=自身.是当前开启()!=自身.是模型开启()
            or not 模型路由.是同一路由集(当前,期望))

    def 拆除(自身):
        '停止观察，并作废迟到的目录与写入结算'
        自身.已拆除=True
        自身.保存代+=1
        自身.目录代+=1
        退订=自身.退订
        自身.退订=None
        if 退订 is not None:
            退订()
