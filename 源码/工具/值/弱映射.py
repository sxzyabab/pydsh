'带值弱映射：以弱键查找并强保留关联值的集合，每个值只属于一个键'
from __future__ import annotations
lazy import weakref

__all__=['带值弱映射']

class 带值弱映射:
    """弱键查找，并强保留关联值的可迭代集合。
    每个值只能属于一个键；不做自动清理"""
    def __init__(自身):
        '构造空弱映射'
        自身._弱键到强保留值=weakref.WeakKeyDictionary()
        自身._强保留值列表=[]

    @property
    def values(自身)->tuple:
        '按插入顺序的活强保留值'
        return tuple(自身._强保留值列表)

    def get(自身,查找键:object)->object|None:
        '读键关联的值；缺席为 None'
        return 自身._弱键到强保留值.get(查找键)

    def 判断持有键(自身,查找键:object)->bool:
        '键是否有关联'
        return 查找键 in 自身._弱键到强保留值

    def set(自身,查找键:object,关联值:object)->带值弱映射:
        '把一个键与一个调用方唯一值关联'
        if 查找键 in 自身._弱键到强保留值:
            旧值=自身._弱键到强保留值[查找键]
            if 旧值 is 关联值:
                return 自身
            自身._摘掉(旧值)
        自身._弱键到强保留值[查找键]=关联值
        自身._强保留值列表.append(关联值)
        return 自身

    def delete(自身,查找键:object)->bool:
        '移除一个关联及其强保留值'
        if 查找键 not in 自身._弱键到强保留值:
            return False
        自身._摘掉(自身._弱键到强保留值.pop(查找键))
        return True

    def _摘掉(自身,关联值:object):
        '按对象身份移除。相等但不相同的值属于别的键，不能碰'
        for 下标 in range(len(自身._强保留值列表)):
            if 自身._强保留值列表[下标] is 关联值:
                del 自身._强保留值列表[下标]
                return

    def clear(自身):
        '移除每个关联与强保留值'
        自身._弱键到强保留值=weakref.WeakKeyDictionary()
        自身._强保留值列表.clear()
