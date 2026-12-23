'''子智能体面板。只画后代树'''
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...绘制.宽度 import 宽度工具
if 仅类型检查:
    from ...绘制.画布 import 画布
    from ...绘制.区域 import 区域
    from .采集 import 子智能体数据

__all__=['子智能体面板']

模式名={'one-shot':'一次性','continuable':'可续','external':'外部'}
原因名={'corrupt':'已损坏','unsupported':'不支持','unavailable':'不可用'}
活动样式={'running':('强调',),'inactive':('次要',)}

class 子智能体面板:
    '子智能体后代树'
    名='子智能体'

    @staticmethod
    def 画(画布:画布,区域:区域,数据:子智能体数据):
        '按深度缩进，诊断行用警告色'
        if len(数据.子智能体行)==0:
            画布.写文本(区域.顶边,区域.左边,'没有子智能体',('次要',))
            return
        for 序,行 in enumerate(数据.子智能体行):
            if 序>=区域.高度:
                break
            if 行.种类=='诊断':
                文本='  '*行.深度+'! '+行.标识+' 不可读：'+原因名.get(行.原因,行.原因)
                样式=('警告',)
            else:
                文本='  '*行.深度+'● '+行.标签+'  '+模式名.get(行.模式,行.模式)
                样式=活动样式.get(行.活动,('次要',))
            画布.写文本(区域.顶边+序,区域.左边,宽度工具.截中间(文本,区域.宽度),
                ('反显',) if 序==数据.选中 else 样式)
