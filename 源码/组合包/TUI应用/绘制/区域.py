'''屏幕区域。坐标只在布局里算，组件只从区域里取'''
from __future__ import annotations
from dataclasses import dataclass as 数据类

__all__=['区域']

@数据类(frozen=True)
class 区域:
    '一块屏幕区域，高宽可以为空'
    顶边:int
    左边:int
    高度:int
    宽度:int

    def 含(自身,行:int,列:int)->bool:
        '判断屏幕坐标是否落在本区域'
        return (自身.顶边<=行<自身.顶边+自身.高度
            and 自身.左边<=列<自身.左边+自身.宽度)

    def 收(自身,上:int=0,左:int=0,下:int=0,右:int=0)->区域:
        '向内收四边，收回负数就夹到零'
        return 区域(
            自身.顶边+上,
            自身.左边+左,
            max(0,自身.高度-上-下),
            max(0,自身.宽度-左-右),
        )
