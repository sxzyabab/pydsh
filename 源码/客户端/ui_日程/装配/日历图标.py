'日期行用的 14 像素日历轮廓。共享图标集里没有这枚'
from __future__ import annotations
lazy from ...ui_基础界面组件 import path,rect,svg

__all__=['日历图标']

class 日历图标(svg):
    '一像素描边的日历。颜色走 currentColor。纯静态'
    def __init__(自身,类名:str|None=None):
        '外框与两条横线，直接在构造时拼好'
        属性={
            'width':'14',
            'height':'14',
            'viewBox':'0 0 14 14',
            'fill':'none',
            'aria-hidden':'true',
            'stroke-width':'1',
        }
        if isinstance(类名,str) and 类名!='':
            属性['class']=类名
        路=[rect({
            'x':'1.4',
            'y':'2.6',
            'width':'11.2',
            'height':'10',
            'rx':'1.6',
            'stroke':'currentColor',
        })]
        for 数据 in ('M1.4 5.6H12.6','M4.4 1.4V3.6M9.6 1.4V3.6'):
            路.append(path({'d':数据,'stroke':'currentColor'}))
        super().__init__(属性,*路)
