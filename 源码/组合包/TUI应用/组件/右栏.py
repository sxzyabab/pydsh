'''右栏。框内一行页签，面板占其余'''
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from .浮层框 import 浮层框工具
if 仅类型检查:
    from ..绘制.画布 import 画布
    from ..绘制.区域 import 区域

__all__=['右栏']

class 右栏:
    '页签行与当前面板'
    @staticmethod
    def 画(画布:画布,区域:区域,页签名:tuple,页号:int,画面板:可调用)->tuple:
        '画面板收 (画布, 内区域)，只画内容，可交回内容命中。交回 (页签命中, 内容命中)，页签命中是 [(行,列起,列止,页号)]'
        if 区域.宽度<4 or 区域.高度<2:
            return [], []
        名=页签名[页号] if 0<=页号<len(页签名) else '面板'
        内=浮层框工具.画区域框(画布,区域,名)
        if 内.宽度<2 or 内.高度<2:
            return [], []
        列=内.左边
        命中=[]
        for 序号,页名 in enumerate(页签名):
            结束=画布.写文本(内.顶边,列,' '+页名+' ',
                ('粗体',) if 序号==页号 else ('次要',))
            命中.append((内.顶边,列,结束-1,序号))
            列=结束+1
            if 列>=内.左边+内.宽度:
                break
        画布.横线(内.顶边+1,内.左边,内.宽度,('边框',))
        内容=内.收(2,0,0,0)
        内容命中=[]
        if 内容.高度>0 and 内容.宽度>0:
            结果=画面板(画布,内容)
            if 结果 is not None:
                内容命中=list(结果)
        return 命中, 内容命中
