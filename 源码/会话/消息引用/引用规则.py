'引用块收成引用节点。相邻段落分隔改成行内空格'
from __future__ import annotations
lazy from .引用文本 import 引用文本工具,查找消息引用区间

__all__=['引用规则','判断可引用']


def 判断可引用(会话:object)->bool:
    '没被移除。子会话必须还能继续，并且父会话还在'
    if 会话 == None or 会话.已经移除 is True:
        return False
    子会话=会话.子智能体
    if 子会话 is None:
        return True
    if not isinstance(子会话,dict):
        return False
    if 'address' not in 子会话:
        return False
    地址=子会话['address']
    if not isinstance(地址,dict):
        return False
    if 'mode' not in 地址 or 'parentAvailable' not in 子会话:
        return False
    return 地址['mode']=='continuable' and 子会话['parentAvailable'] is True


def 匹配引用(文本:str,起点:int)->dict|None:
    '从起点往后找下一处引用，或两段之间的空行'
    for 范围 in 查找消息引用区间(文本):
        for 开始 in (范围.起点-2,范围.起点,范围.终点):
            if 开始<起点:
                continue
            if 开始==范围.起点:
                return {
                    'id':'quote',
                    'start':开始,
                    'end':范围.终点,
                    'data':{'text':引用文本工具.解码引用文本(文本[开始:范围.终点])},
                }
            if 文本[开始:开始+2]=='\n\n':
                return {
                    'id':'text',
                    'start':开始,
                    'end':开始+2,
                    'data':{'text':'\n\n','display':' '},
                }
    return None


引用规则={
    'id':'quote',
    'order':-10,
    'match':匹配引用,
}
