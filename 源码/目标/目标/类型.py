'目标域的线协议结构。字段名是持久载荷与投影检查点的键，不翻译'
from typing import Literal,TypedDict,NotRequired

目标标识=str

class 目标引用(TypedDict):
    '一次比较交换用的目标修订身份'
    id:目标标识
    revision:int

class 创建目标请求(TypedDict):
    '创建输入。省略轮次上限时由服务配置补齐'
    objective:str
    maxGoalRounds:NotRequired[int]

class 创建目标结果(TypedDict):
    '远程创建只回身份，不回完整视图'
    ref:目标引用

class 编辑目标请求(TypedDict):
    '编辑会改的字段，至少要有一个'
    objective:NotRequired[str]
    maxGoalRounds:NotRequired[int]

目标阶段=Literal['active','paused','blocked','complete']

class 目标阻塞原因(TypedDict):
    '阻塞说明。code 给机器路由，message 给人看'
    code:str
    message:str

class 目标快照(TypedDict):
    '每次非清除变更写入的完整持久状态'
    id:目标标识
    revision:int
    objective:str
    phase:目标阶段
    maxGoalRounds:int
    blockedReason:NotRequired[目标阻塞原因]

目标武装=Literal['armed','disarmed']

class 目标武装变更(TypedDict):
    '进程内武装变化时发给界面的载荷'
    sessionId:str
    goal:NotRequired[dict]

class 目标视图(TypedDict):
    '当前目标。持久字段来自日志，activation 只活在本进程'
    id:目标标识
    revision:int
    objective:str
    phase:目标阶段
    maxGoalRounds:int
    roundsStarted:int
    createdAt:int
    updatedAt:int
    activation:目标武装
    blockedReason:NotRequired[目标阻塞原因]

class 目标投影(TypedDict):
    '检查点里的当前目标。不含进程内武装'
    goal:目标快照
    roundsStarted:int
    createdAt:int
    updatedAt:int

class 目标投影状态(TypedDict):
    '投影登记表保存的检查点。failure 记下第一次回放失败'
    current:目标投影|None
    seenGoalIds:list
    failure:str|None
