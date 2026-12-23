'''转录视口。只画视口给出的可见行，不碰模型'''
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ..绘制.视觉 import 字形
from ..绘制.宽度 import 宽度工具
from .浮层框 import 浮层框工具
if 仅类型检查:
    from ..绘制.画布 import 画布
    from ..绘制.区域 import 区域

__all__=['转录视图']

class 转录视图:
    '中栏转录框：可见行、选区反显、滚动条与新内容徽标'
    @staticmethod
    def 画(画布:画布,区域:区域,行们:list,选区:tuple|None,滚动条:str,新行数:int,标题:str='对话'):
        '''行们是 [(片断行, 全局行号)]；选区是 (起,止) 或 None。
        框内右缘留一列给滚动条，正文宽度比内区域少一列。'''
        if 区域.宽度<4 or 区域.高度<2:
            return
        内=浮层框工具.画区域框(画布,区域,标题)
        if 内.宽度<2 or 内.高度<1:
            return
        正文宽=内.宽度-1
        for 序,(片断,全局行) in enumerate(行们):
            行=内.顶边+序
            if 行>=内.顶边+内.高度:
                break
            if 选区 is not None and 选区[0]<=全局行<=选区[1]:
                片断=[(文本,('反显',)) for 文本,_ in 片断]
            画布.写行(行,内.左边,片断,正文宽)
        列=内.左边+内.宽度-1
        for 序,字 in enumerate(滚动条):
            画布.写文本(内.顶边+序,列,字,('边框',))
        if 新行数>0:
            徽标=f' {字形.回底} 新内容 {新行数} 行 '
            画布.写文本(内.顶边+内.高度-1,
                max(内.左边,内.左边+内.宽度-宽度工具.字符串宽度(徽标)-1),徽标,('强调',))
