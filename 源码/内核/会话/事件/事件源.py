from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ..日志.会话 import 会话
    from ..存储.存储服务 import 会话存储
    from .信封 import 会话事件

__all__=['会话事件监听','事件源','投影面','投影集合']

@数据类(frozen=True)
class 事件条目:
    '事件窗里的一条。线值只造一次，界面按对象身份认出同一条'
    事件:object
    线值:dict

    def 转字典(自身)->dict:
        '交给界面时按原键组回'
        return 自身.线值

@数据类(frozen=True)
class 窗变更:
    '这一次窗变化。种类为 replace 或 append'
    种类:str
    条目:tuple

    def 转字典(自身)->dict:
        '交给界面时按原键组回'
        return {'kind':自身.种类,'entries':[项.转字典() for 项 in 自身.条目]}

@数据类(frozen=True)
class 事件窗:
    '一份事件窗快照。还有更多恒为假，内核日志一次给全'
    条目:tuple
    还有更多:bool
    修订:int
    变更:窗变更

    def 转字典(自身)->dict:
        '交给界面时按原键组回。entries 与 change 里的条目是同一批线值'
        return {
            'entries':[项.转字典() for 项 in 自身.条目],
            'hasMore':自身.还有更多,
            'revision':自身.修订,
            'change':自身.变更.转字典(),
        }


class 会话事件监听:
    '''只针对一份会话的 session/event 监听。

    整份源只挂一次 ctx 监听，事件抵达时按会话 id 过滤，
    所以同一存储下的多份源不会各自多挂一条监听
    '''

    def __init__(自身,存储:会话存储,标识:str,收到:可调用):
        '记下过滤条件与回调。第一次调用 开始 才真正挂上'
        自身._存储=存储
        自身._标识=标识
        自身._收到=收到
        自身._退订=None

    def 开始(自身):
        '首次调用挂上监听，之后复用同一条'
        if 自身._退订 is not None:
            return
        def 当事件(派发对象:object,会话:object,事件:会话事件|None=None):
            '别份会话的事件直接丢掉'
            if getattr(会话,'id',None)!=自身._标识:
                return
            自身._收到(事件)
        自身._退订=自身._存储.ctx.监听('session/event',当事件)

    def 拆除(自身):
        '摘掉监听。重复调用不再摘第二次'
        退订=自身._退订
        自身._退订=None
        if callable(退订):
            退订()


class 事件源:
    '一份会话的事件窗。两次追加之间 读快照 是同一个对象'

    def __init__(自身,会话对象:会话,存储:会话存储):
        '用当前日志做替换窗，之后只追加'
        自身._标识=会话对象.id
        自身._存储=存储
        自身._条目=[
            事件条目(事件,{'type':'event','event':事件.转字典()})
            for 事件 in 会话对象.events
        ]
        自身._修订=0
        条目元组=tuple(自身._条目)
        自身._快照=事件窗(
            条目元组,False,0,窗变更('replace',条目元组),#内核日志一次给全
        ).转字典()
        自身._监听器=会话事件监听(存储,自身._标识,自身._收到事件)
        自身._监听器.开始()
        #监听挂上之前追加的事件也要补进窗；序号已在窗里的会被 _追加 跳过
        for 事件 in 会话对象.events:
            自身._追加(事件)

    def _收到事件(自身,事件:会话事件):
        '别份会话的事件已在监听器里过滤掉'
        自身._追加(事件)

    def 读快照(自身)->dict:
        '当前事件窗'
        return 自身._快照

    def 订(自身,回调:可调用)->可调用:
        '这份事件窗追加了新事件就叫一次'
        def 变化(标识:str):
            '别份会话的追加直接丢掉'
            if 标识!=自身._标识:
                return
            回调()
        return 自身._存储.ctx.监听('session/event-window-appended',变化)

    def _追加(自身,事件:会话事件):
        '序号已经在窗里就不再发一次'
        if 事件.序号<len(自身._条目):#已经发布过
            return
        条目=事件条目(事件,{'type':'event','event':事件.转字典()})
        自身._条目.append(条目)
        自身._修订+=1
        自身._快照=事件窗(
            tuple(自身._条目),False,自身._修订,窗变更('append',(条目,)),
        ).转字典()
        自身._存储.ctx.广播('session/event-window-appended',自身._标识)

    def 拆除(自身):
        '摘掉事件监听'
        自身._监听器.拆除()


class 投影面:
    '一个按键取得的可观察投影。本包内部一律用 取快照() 与 订()'

    __slots__=('_集合','_键','_序号','_值')

    def __init__(自身,集合:投影集合,键:str):
        '集合提供 读取 与 序号；键决定读哪一面'
        自身._集合=集合
        自身._键=键
        自身._序号=None
        自身._值=None

    def 取快照(自身)->object|None:
        '日志序号没变就交回上次的值，变了才重算'
        序号=自身._集合.序号()
        if 自身._序号!=序号:
            自身._序号=序号
            自身._值=自身._集合.读取(自身._键)
        return 自身._值

    def 订(自身,回调:可调用)->可调用:
        '这份会话的投影被作废时通知'
        def 变化(标识:str):
            '别份会话的作废直接丢掉'
            if 标识!=自身._集合.会话标识():
                return
            回调()
        return 自身._集合.上下文().监听('session/projections-invalidated',变化)


class 投影集合:
    '按键取可观察面。没有 wire 值时快照是 None，面本身一直在'

    def __init__(自身,会话对象:会话,存储:会话存储):
        '先不订阅，第一次取面再听事件'
        自身._会话=会话对象
        自身._存储=存储
        自身._面={}
        自身._监听器=会话事件监听(存储,会话对象.id,自身._收到事件)

    def _收到事件(自身,事件:会话事件):
        '这份会话有新事件就把全部面标成作废'
        自身._存储.ctx.广播('session/projections-invalidated',自身._会话.id)

    def 面(自身,键:str)->投影面:
        '同一键始终返回同一个面'
        已有=自身._面.get(键)
        if 已有 is not None:
            return 已有
        面=投影面(自身,键)
        自身._面[键]=面
        自身._监听器.开始()
        return 面

    def 会话标识(自身)->str:
        '这一份投影集合属于哪份会话'
        return 自身._会话.id

    def 上下文(自身)->上下文:
        '这一份集合所在树的上下文'
        return 自身._存储.ctx

    def 序号(自身)->int:
        '缓存判断用的会话序号'
        return 自身._会话.seq

    def 读取(自身,键:str)->object|None:
        '消息解释器在投影列表里，没有界面要的 wire 值。现值只读 sessionProjections'
        for 项 in 自身._存储.投影列表:
            if isinstance(项,dict) and (项.get('key')==键 or 项.get('type')==键):
                return None
        注册表=自身._存储.ctx.get('sessionProjections')
        if 注册表 is None:
            return None
        值表=注册表.快照(自身._会话)['values']
        return 值表[键] if 键 in 值表 else None

    def 拆除(自身):
        '摘掉事件监听'
        自身._监听器.拆除()
