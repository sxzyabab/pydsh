'视图侧的投影小件：最后格下标、时间线块与用量累计'
from __future__ import annotations
lazy from ..支撑.轨迹记录 import 轨迹用量,账本轮次

__all__=['视图投影']


class 视图投影:
    '账本轮次与用量在视图层的换算。时间线块仍是会话线载荷'
    @staticmethod
    def 含调用(调用列:tuple|list|None,调用标识:object)->bool:
        '这些根调用里有没有这个标识'
        for 调用 in 调用列 or ():
            if 调用.含调用(调用标识):
                return True
        return False

    @staticmethod
    def 最后格下标(轮次列:tuple)->int:
        '布局里最大的单元格下标'
        最后=0
        for 轮次 in 轮次列:
            最后=max(最后,轮次.最大格下标)
        return 最后

    @staticmethod
    def 时间线块(块:object)->dict:
        '时间线不带正文，只留结构与调用身份。块保持线载荷形态'
        种类=块.get('kind') if isinstance(块,dict) else None
        if 种类=='text':
            return {'kind':'text','text':''}
        if 种类=='reasoning':
            return {'kind':'reasoning','text':''}
        if 种类=='image':
            return 块
        if 种类=='tool-call':
            return {'kind':'tool-call','callId':块.get('callId'),'name':块.get('name'),'argsRaw':''}
        return {'kind':'other','block':None}

    @staticmethod
    def 请求用量(值:object)->轨迹用量|None:
        '提供方用量收成轨迹用量'
        return 轨迹用量.从提供方(值)

    @staticmethod
    def 加用量(合计:轨迹用量|None,用量:轨迹用量|None)->轨迹用量|None:
        '把一份用量加进累计；两边都没有时是 None'
        if 用量 is None:
            return 合计
        if 合计 is None:
            return 用量
        return 合计.累加(用量)
