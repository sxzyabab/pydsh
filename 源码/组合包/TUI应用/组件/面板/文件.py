'''文件面板。只画目录树与预览'''
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...绘制.宽度 import 宽度工具
if 仅类型检查:
    from ...绘制.画布 import 画布
    from ...绘制.区域 import 区域
    from .采集 import 文件数据

__all__=['文件面板']

class 文件面板:
    '目录树与文件预览'
    名='文件'

    @staticmethod
    def 画(画布:画布,区域:区域,数据:文件数据)->list:
        '路径一行，条目若干行，预览占剩余高度。交回 [(屏幕行, 条目序号)] 供鼠标命中'
        画布.写文本(区域.顶边,区域.左边,宽度工具.截中间('文件 '+数据.路径,区域.宽度),('粗体',))
        列表高=区域.高度-1-(len(数据.预览) if 数据.预览 is not None else 0)
        if 列表高<1:
            列表高=1
        起=max(0,数据.选中-列表高+1)
        命中=[]
        for 序 in range(起,min(len(数据.条目),起+列表高)):
            条目=数据.条目[序]
            屏幕行=区域.顶边+1+序-起
            画布.写文本(屏幕行,区域.左边,
                宽度工具.截中间(('▸ ' if 条目.是目录 else '  ')+条目.名称,区域.宽度),
                ('反显',) if 序==数据.选中 else ())
            命中.append((屏幕行,序))
        if 数据.预览 is not None:
            顶=区域.顶边+1+列表高
            for 序,行 in enumerate(数据.预览):
                if 顶+序>=区域.顶边+区域.高度:
                    break
                画布.写文本(顶+序,区域.左边,宽度工具.切到宽度(行,区域.宽度)[0],('次要',))
        return 命中
