'引导卡片上的终端图形。调用处只传尺寸与类名'
from __future__ import annotations
lazy from pywebbridge.元素.SVG import svg
lazy from ..ui_基础界面组件 import path#提示符笔画

__all__=['终端图形']


class 终端图形(svg):
    '一枚终端提示符图形，给引导卡片当图标'
    def __init__(自身,窗口:object,尺寸:int,类名:str|None):
        属性={
            'xmlns':'http://www.w3.org/2000/svg',
            'width':str(尺寸),
            'height':str(尺寸),
            'viewBox':'0 0 36 36',
            'fill':'none',
        }
        if 类名:
            属性['class']=类名
        笔=[path({'d':笔画,'stroke':'#679EFE','strokeWidth':'3.5'}) for 笔画 in (
            'M10 11L16.606 17.606C16.6841 17.6841 16.6841 17.8107 16.606 17.8888L10 24.4948',
            'M20.1211 24.4946H26.8685',
        )]
        super().__init__(属性,*笔)
