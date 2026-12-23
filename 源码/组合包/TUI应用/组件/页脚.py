'''页脚。一行当前可用键，随焦点变化；右端放模型与上下文占比'''
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ..绘制.宽度 import 宽度工具
if 仅类型检查:
    from ..绘制.画布 import 画布
    from ..绘制.区域 import 区域

__all__=['页脚']

class 页脚:
    '左侧键位提示，右侧模型与上下文占比'
    @staticmethod
    def 画(画布:画布,区域:区域,文本:str,模型:str='',上下文占比:int=-1):
        '宽度不够时先截左侧'
        if 区域.高度==0:
            return
        右=[]
        if 模型!='':
            右.append((模型,('目录',)))
        if 上下文占比>=0:
            if len(右)>0:
                右.append((' · ',('次要',)))
            右.append(('上下文 ',('次要',)))
            右.append((str(上下文占比)+'%',('强调',)))
        右宽=sum(宽度工具.字符串宽度(片段) for 片段,_ in 右)
        if 文本!='':
            左宽=max(1,区域.宽度-右宽-2)
            画布.写文本(区域.顶边,区域.左边+1,宽度工具.切到宽度(文本,左宽)[0],('次要',))
        if 右宽>0 and 右宽<区域.宽度:
            画布.写行(区域.顶边,区域.左边+区域.宽度-右宽,右,右宽)
