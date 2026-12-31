'给客户端读的 token 投影词表。三个视图都是线路载荷，按原键保留 dict'

lazy from typing import NotRequired, TypedDict

__all__ = ['用量投影', '压力投影', '分解投影']


class 用量投影(TypedDict):
    '四个互不相交的累计桶；推理已经含在 outputTokens 里'
    uncachedInputTokens: int
    outputTokens: int
    cacheReadTokens: int
    cacheWriteTokens: int


class 压力投影(TypedDict):
    '三个字段各记最近一次来源，不是同一次请求的原子观测；缺席表示还没有对应事件'
    pressureTokens: NotRequired[int]
    projectedTokens: NotRequired[int]
    contextWindow: NotRequired[int]


class 分解投影(TypedDict):
    '固定密度启发式下的构成；三项之和不等于提供方锚定的 projectedTokens'
    systemTokens: int
    toolsTokens: int
    messageTokens: int
