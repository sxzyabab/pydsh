'目标域的宿主侧词汇：实时视图、持久变更载荷、消息归因、回放折叠，以及作用域内的 goal/changed 事件'
from typing import Literal,TypedDict,NotRequired,Union
from .类型 import 目标标识,目标引用,目标快照,目标视图

目标操作=Literal['create','edit','pause','resume','complete','block','clear']#记入持久源变更的目标状态动词

class 目标快照变更元(TypedDict):
    '由持久 goal/change 事件提交的整快照目标变更'
    kind:Literal['goal/change']
    version:Literal[1]
    operation:Literal['create','edit','pause','resume','complete','block']
    goal:目标快照
    roundsStarted:int
    createdAt:int
    updatedAt:int

class 目标清除变更元(TypedDict):
    '当前目标被清除时保留的墓碑'
    kind:Literal['goal/change']
    version:Literal[1]
    operation:Literal['clear']
    cleared:目标引用#修订比被清快照多一
    clearedAt:int

目标变更元=Union[目标快照变更元,目标清除变更元]#目标域自有会话事件携带的持久变更联合

class 目标消息来源(TypedDict):
    '已接纳续跑轮次的消息归因'
    kind:Literal['goal']
    goalId:目标标识
    revision:int#入队时的修订
    round:int#须为正数

class 目标折叠结果(TypedDict):
    '持久目标事实的纯回放结果，不含进程内武装'
    roundsStarted:int
    goal:NotRequired[目标快照]#清除后或首次创建前缺席
    createdAt:NotRequired[int]
    updatedAt:NotRequired[int]
    lastRef:NotRequired[目标引用]#含清除墓碑

class 目标已变更(TypedDict):
    '一次持久目标变更提交后的实时通知'
    operation:目标操作
    ref:目标引用
    goal:NotRequired[目标视图]#清除墓碑时缺席

