'''变更面板。只画写类工具'''
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...绘制.宽度 import 宽度工具
if 仅类型检查:
    from ...绘制.画布 import 画布
    from ...绘制.区域 import 区域
    from .采集 import 变更数据

__all__=['变更面板']

class 变更面板:
    '本轮写类工具调用'
    名='变更'

    @staticmethod
    def 画(画布:画布,区域:区域,数据:变更数据):
        '一行一次写入，失败标红'
        if len(数据.变更行)==0:
            画布.写文本(区域.顶边,区域.左边,'本轮没有文件改动',('次要',))
            return
        for 序,行 in enumerate(数据.变更行):
            if 序>=区域.高度:
                break
            标记={'成功':'✓','失败':'✗'}.get(行.状态,'⋯')
            样式={'成功':('成功',),'失败':('错误',)}.get(行.状态,('强调',))
            画布.写文本(区域.顶边+序,区域.左边,
                宽度工具.截中间(' '+标记+' '+行.名字+'  '+行.摘要,区域.宽度),
                ('反显',) if 序==数据.选中 else 样式)
