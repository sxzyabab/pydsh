'''轨迹面板。只画事件表'''
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...绘制.宽度 import 宽度工具
if 仅类型检查:
    from ...绘制.画布 import 画布
    from ...绘制.区域 import 区域
    from .采集 import 轨迹数据

__all__=['轨迹面板']

显示条数=200

class 轨迹面板:
    '最近一段事件表'
    名='轨迹'

    @staticmethod
    def 画(画布:画布,区域:区域,数据:轨迹数据):
        '取最近一段事件，按偏移画'
        窗口=数据.事件[-显示条数:] if len(数据.事件)>显示条数 else 数据.事件
        行数=max(1,区域.高度-1)
        最大=max(0,len(窗口)-行数)
        偏移=max(0,min(数据.偏移,最大))
        起=max(0,len(窗口)-行数-偏移)
        画布.写文本(区域.顶边,区域.左边,f'事件 {len(数据.事件)} 条',('粗体',))
        for 序 in range(起,min(len(窗口),起+行数)):
            事件=窗口[序]
            画布.写文本(区域.顶边+1+序-起,区域.左边,
                宽度工具.截中间(f' {事件.序号}  {事件.类型}',区域.宽度),
                ('错误',) if 事件.类型=='turn/end' else ())
