'步骤、压缩与合计共用的 token 用量'
from __future__ import annotations
lazy import math

__all__=['是数','上下文词数','输出词数','缓存读词数','缓存写词数','缓存命中率']


def 是数(数值:object)->bool:
    '有限数字。布尔不算'
    if isinstance(数值,bool) or not isinstance(数值,(int,float)):
        return False
    return math.isfinite(数值)


def 报过(用量:object)->bool:
    '这份用量是否报过任一桶'
    if not isinstance(用量,dict):
        return False
    return 'inputTokens' in 用量 or 'outputTokens' in 用量 or 'cacheReadTokens' in 用量 or 'cacheWriteTokens' in 用量


def 上下文词数(用量:object)->int|None:
    '输入、缓存读、缓存写互不重叠。没报过则没有上下文'
    if not 报过(用量):
        return None
    return (用量.get('inputTokens') or 0)+(用量.get('cacheReadTokens') or 0)+(用量.get('cacheWriteTokens') or 0)


def 输出词数(用量:object)->int|None:
    '报过用量才取输出词数'
    if not 报过(用量):
        return None
    return 用量.get('outputTokens')


def 缓存读词数(用量:object)->int|None:
    '没报缓存读就是没有'
    if not isinstance(用量,dict):
        return None
    return 用量.get('cacheReadTokens')


def 缓存写词数(用量:object)->int|None:
    '没报缓存写就是没有'
    if not isinstance(用量,dict):
        return None
    return 用量.get('cacheWriteTokens')


def 缓存命中率(用量:object)->float|None:
    '缓存读占提示词的比例，落在 0 到 1。推不出来就是没有'
    上下文=上下文词数(用量)
    if 上下文 is None or 上下文<=0:
        return None
    读=缓存读词数(用量)
    if 读 is None:
        return None
    return min(1,读/上下文)
