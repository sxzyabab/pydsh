'会话和聊天状态面上的上下文占用'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=['上下文占用']

@数据类(frozen=True)
class 上下文占用:
    '''一份上下文占用的读数。
    百分比夹在 0 到 100，令牌数与窗口都是上游压力投影给的原始计数。'''
    百分比:int
    已用令牌:int
    窗口令牌:int

    @staticmethod
    def 从原始(压力:object)->上下文占用|None:
        '分子和容量都已知时才给出占用，否则为 None'
        if not isinstance(压力,dict):
            return None
        已用=压力['projectedTokens'] if 'projectedTokens' in 压力 and 压力['projectedTokens'] is not None else 压力.get('pressureTokens')
        if 已用 is None or 压力.get('contextWindow') is None:
            return None
        窗口=压力['contextWindow']
        return 上下文占用(
            百分比=min(100,round(已用/窗口*100)),
            已用令牌=已用,
            窗口令牌=窗口,
        )
