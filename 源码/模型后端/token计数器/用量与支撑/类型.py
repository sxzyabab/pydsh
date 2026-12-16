'回放 token 计量的配置与测量词表'

from typing import Literal, TypedDict

from ..投影.投影 import 用量投影, 压力投影, 分解投影

__all__ = [
    '计量配置', '测量基线', '表面节点', '令牌测量',
    '用量投影', '压力投影', '分解投影',
]

计量配置 = dict


class 表面节点(TypedDict):
    'tokens 按所测路由计价，heuristicTokens 与路由无关'
    seq: int
    tokens: int
    heuristicTokens: int


class 测量基线无(TypedDict):
    '还没有可锚定的请求'
    kind: Literal['none']
    tokens: Literal[0]


class 测量基线估算(TypedDict):
    '整封请求的固定启发式'
    kind: Literal['estimated']
    tokens: int


class 测量基线用量(TypedDict):
    '最近一次成功调用的提供方用量'
    kind: Literal['usage']
    tokens: int
    usage: dict


测量基线 = 测量基线无 | 测量基线估算 | 测量基线用量


class 令牌测量(TypedDict):
    '某一已消费日志修订处拆出来的请求压力与表面。logRevision 等于下一条未读序号'
    logRevision: int
    baseline: 测量基线
    surfaceDeltaTokens: int
    totalTokens: int
    surfaceTokens: int
    nodes: list
