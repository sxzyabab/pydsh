'重叠的账号覆盖层共同占有背景的 inert'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from weakref import WeakKeyDictionary as 弱引用键字典

__all__=['取得覆盖层惰性','覆盖层惰性工具']

#一张页面一份持有表。多页并存时各管各的 inert，不互相放开
_页表=弱引用键字典()


class 覆盖层惰性工具:
    '按页面取出覆盖层持有表'

    @staticmethod
    def 持有表(元素:object)->list:
        '这个元素所在页面的持有表'
        文档=元素.ownerDocument
        已有=_页表.get(文档)
        if 已有 is None:
            已有=[]
            _页表[文档]=已有
        return 已有


def 取得覆盖层惰性(元素:object)->可调用:
    '挡住背景。最后一个占有者放开时恢复原来的 inert'
    持有者=覆盖层惰性工具.持有表(元素)
    状态=None
    for 项 in 持有者:
        if 项['元素'] is 元素:
            状态=项
            break
    if 状态 is None:
        状态={'元素':元素,'count':0,'previous':元素.inert}
        持有者.append(状态)
    状态['count']+=1
    元素.inert=True
    已放开={'值':False}
    def 放开():
        '重复放开无效。计数到零才恢复'
        if 已放开['值']:
            return
        已放开['值']=True
        状态['count']-=1
        if 状态['count']==0:
            元素.inert=状态['previous']
            if 状态 in 持有者:
                持有者.remove(状态)
    return 放开
