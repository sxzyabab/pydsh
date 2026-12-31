'搜索结果溢出前，确认这次顶层调用仍由本工具拥有'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具执行,工具定义

class 直调校验工具:
    '事后臂改写前的归属校验：这次结果是否仍由本工具拥有'

    @staticmethod
    def 已接受直调值(上下文:上下文,工具:工具定义,执行:工具执行,结果:dict,决策:dict)->object:
        """下游接受了结果、没有改写 content 或 value、调用没有 parent、工具名仍对得上、结果不是错误，且注册表里这个名字还是本工具时，返回规范值。否则返回 None。
        kind、content、value、parent、name、agent、isError 是工具事后策略的线上字段，只在这里读。
        """
        if 决策.get('kind')!='accept':
            return None
        if 决策.get('content') is not None:
            return None
        if 'value' in 决策:
            return None
        if 执行.父令牌 is not None:
            return None
        执行名=执行.工具名
        if 执行名!=工具.名称:
            return None
        if 'isError' in 结果 and 结果['isError']:
            return None
        if 上下文.tools.获取(执行名,执行.智能体) is not 工具:
            return None
        return 结果['value']
