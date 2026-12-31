'时间线图标。字形是三条横线和三个圆点'
from __future__ import annotations
lazy from pywebbridge.元素.SVG import circle,path,svg
lazy from ..样式_时间线 import 样式模块

__all__=['时间线图标','样式模块']


class 时间线图标(svg):
    '三条横线与三个圆点的时间线字形。调用方负责无障碍名字'
    def __init__(自身,尺寸:int=16):
        '字形固定，只换边长'
        super().__init__({
            'width':str(尺寸),
            'height':str(尺寸),
            'viewBox':'0 0 16 16',
            'fill':'none',
            'stroke':'currentColor',
            'stroke-width':'1',
            'stroke-linecap':'round',
            'stroke-linejoin':'round',
            'aria-hidden':'true',
        },
            path({'d':'M3.5 4.75v2M3.5 9.25v2'}),
            circle({'cx':'3.5','cy':'3.5','r':'1.25'}),
            circle({'cx':'3.5','cy':'8','r':'1.25'}),
            circle({'cx':'3.5','cy':'12.5','r':'1.25'}),
            path({'d':'M7 3.5h6M7 8h4M7 12.5h6'}),
        )
