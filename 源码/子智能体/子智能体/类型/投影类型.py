from typing import Literal,NotRequired,TypedDict

class 子智能体名录一次性条目(TypedDict):
    id:str
    createdAt:int
    mode:Literal['one-shot']
    label:NotRequired[str]

class 子智能体名录外部条目(TypedDict):
    '没有本地子会话的外部执行'
    id:str
    createdAt:int
    mode:Literal['external']
    label:NotRequired[str]

class 子智能体名录可续运行条目(TypedDict):
    id:str
    createdAt:int
    mode:Literal['continuable']
    label:str

class 子智能体名录未知条目(TypedDict):
    '无法识别的目录模式'
    id:str
    createdAt:int
    mode:Literal['unknown']
    label:NotRequired[str]

子智能体名录条目=子智能体名录一次性条目|子智能体名录外部条目|子智能体名录可续运行条目|子智能体名录未知条目

class 子智能体计时活动(TypedDict):
    '当前未到达 turn/end 的开放回合的同一切片边界'
    since:int
    through:int

class 子智能体计时投影(TypedDict):
    '一份有描述符的子会话的耐久活动回合计时'
    settledMs:int#子体自身描述符之后、已完成回合累计的毫秒
    active:NotRequired[子智能体计时活动]
    lastTurnCompleted:NotRequired[bool]#描述符之后最近一个已关闭回合是否正常完成

class 子智能体一次性身份投影(TypedDict):
    '终态一次性子体的耐久身份'
    mode:Literal['one-shot']
    label:NotRequired[str]
    seq:int#折叠出本身份的 subagent/descriptor 事件的 seq

class 子智能体可续运行身份投影(TypedDict):
    '可恢复对话的耐久身份'
    mode:Literal['continuable']
    label:str
    seq:int#折叠出的描述符事件 seq；自身后缀证明见一次性臂

子智能体身份投影=子智能体一次性身份投影|子智能体可续运行身份投影

# 会话投影图扩充（仅文档；SessionProjectionMap）：
# subagentCatalog: 子智能体名录条目[] — 按父目录事件顺序的直接子体。
# subagentTiming: 子智能体计时投影 — 有描述符的子智能体会话的活动回合时长。
# subagent: 子智能体身份投影 | None — null 哨兵 ⟺ 没有合法描述符（缺失、畸形或无法识别版本）；故意可序列化。
