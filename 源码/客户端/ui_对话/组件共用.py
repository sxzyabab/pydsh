'组件共用的落点与身份比较'
from __future__ import annotations
__all__=['组件身份工具']


class 组件身份工具:
    '组件之间共用的两个判断：序列逐项同引用，描述换成页面节点'

    @staticmethod
    def 同引用(左:object,右:object)->bool:
        '长度与每项 is 都成立'
        return len(左)==len(右) and all(甲 is 乙 for 甲,乙 in zip(左,右))

    @staticmethod
    def 落地(页面:object,值:object)->object|None:
        '描述换成页面节点。已经是页面节点就原样返回'
        if 值 is None:
            return None
        if getattr(type(值),'元素标识',None) is not None:
            return 页面.创建元素(值)
        return 值

