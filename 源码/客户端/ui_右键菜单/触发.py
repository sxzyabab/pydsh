'右键与 Shift+F10 的手势。只交出描述属性，不建订阅'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=['菜单位置']


@数据类(frozen=True)
class 菜单位置:
    '视口坐标，单位是 CSS 像素'
    横坐标:int|float
    纵坐标:int|float
