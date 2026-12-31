'本地宿主的纯协议翻译：服务器能力允许什么，以及如何把其 Location/LocationLink/Hover 载荷归一成缝的封闭结果联合'
from __future__ import annotations
lazy from ..语言服务器 import (
    语言服务器协议错误,语言服务器响应畸形,
    语言服务器位置,语言服务器范围,语言服务器定位,语言服务器悬停,
)


class 范围工具:
    '线协议范围与缝范围之间的转换和守卫'

    @staticmethod
    def 转换范围(范围:dict)->语言服务器范围:
        '把线协议范围转成缝范围。范围是 dict'
        起点=范围['start']
        终点=范围['end']
        return 语言服务器范围(
            语言服务器位置(起点['line'],起点['character']),
            语言服务器位置(终点['line'],终点['character']),
        )

    @staticmethod
    def 是范围(范围值:object)->bool:
        '两种位置形态共用的结构范围守卫。范围是 dict'
        if isinstance(范围值,dict) is False:
            return False
        if 'start' not in 范围值 or 'end' not in 范围值:
            return False
        return 坐标工具.是位置(范围值['start']) and 坐标工具.是位置(范围值['end'])


class 坐标工具:
    '线坐标与位置结构守卫'

    @staticmethod
    def 是协议坐标(坐标值:object)->bool:
        '线坐标是否为有效的非负整数。排除布尔'
        if isinstance(坐标值,bool):#bool 是 int 的子类，不能当坐标
            return False
        return isinstance(坐标值,int) and 坐标值>=0

    @staticmethod
    def 是位置(位置值:object)->bool:
        '结构位置守卫。位置是 dict'
        if isinstance(位置值,dict) is False:
            return False
        if 'line' not in 位置值 or 'character' not in 位置值:
            return False
        return 坐标工具.是协议坐标(位置值['line']) and 坐标工具.是协议坐标(位置值['character'])


class 畸形响应工具:
    '畸形服务器结果载荷的结构化错误'

    @staticmethod
    def 生成畸形响应(消息:str)->语言服务器响应畸形:
        '为畸形服务器结果载荷创建稳定的结构化错误'
        return 语言服务器响应畸形(消息)


class 标记字符串工具:
    'MarkedString 渲染'

    @staticmethod
    def 渲染带标记字符串(标记值:object)->str:
        '渲染一个 MarkedString'
        if isinstance(标记值,str):
            return 标记值
        return '```'+str(标记值['language'])+'\n'+str(标记值['value'])+'\n```'
