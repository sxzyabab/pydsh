'''任务面板。只画任务行'''
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...绘制.宽度 import 宽度工具
if 仅类型检查:
    from ...绘制.画布 import 画布
    from ...绘制.区域 import 区域
    from .采集 import 任务数据

__all__=['任务面板']

状态名={
    'running':'运行中',
    'stopping':'停止中',
    'completed':'完成',
    'failed':'失败',
    'killed':'已终止',
}

状态样式={
    'running':('强调',),
    'stopping':('警告',),
    'completed':('成功',),
    'failed':('错误',),
    'killed':('错误',),
}

class 任务面板:
    '后台任务列表'
    名='任务'

    @staticmethod
    def 画(画布:画布,区域:区域,数据:任务数据):
        '一行一任务'
        if len(数据.任务行)==0:
            画布.写文本(区域.顶边,区域.左边,'没有后台任务',('次要',))
            return
        for 序,任务 in enumerate(数据.任务行):
            if 序>=区域.高度:
                break
            文本=('▌' if 序==数据.选中 else ' ')+任务.标识+'  '+任务.标签+'  '+状态名.get(任务.状态,任务.状态)
            画布.写文本(区域.顶边+序,区域.左边,宽度工具.截中间(文本,区域.宽度),
                ('反显',) if 序==数据.选中 else 状态样式.get(任务.状态,('次要',)))
