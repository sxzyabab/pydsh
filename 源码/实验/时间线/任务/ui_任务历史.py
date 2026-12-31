'任务更改记录。完整详情仍在任务上，这里只显示修订预览'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import div,li,ul
lazy from ..策略.周期 import 周期工具
lazy from ..样式_时间线 import 样式模块
if 仅类型检查:
    from ..记录.校验任务 import 时间线任务

__all__=['任务历史视图']


class 弱化段(div):
    '更改记录里的一行灰字'
    def __init__(自身,文本:str):
        '只有文字不同'
        super().__init__({'class':'timeline-muted','data-dsh-css':样式模块},文本)


class 任务历史视图:
    '任务修订历史的界面构造'
    @staticmethod
    def 生成(任务:时间线任务,现在:int)->object:
        '从新到旧列出修订'
        历史=list(任务.历史)
        if len(历史)==0:
            return div({'class':'timeline-task-history','data-dsh-css':样式模块},
                div({},'更改记录'),
                弱化段('暂无更改记录'),)
        项列=[]
        for 修订 in reversed(历史):
            子节点=[
                修订.标题+' · '+修订.状态+' · '+周期工具.格式化时长(max(0,现在-修订.时刻)),
            ]
            if 修订.笔记:
                子节点.append(弱化段(修订.笔记))
            项列.append(li({'class':'timeline-annotation','data-dsh-css':样式模块},*子节点))
        return div({'class':'timeline-task-history','data-dsh-css':样式模块},
            div({},'更改记录'),
            ul({'class':'timeline-annotation-list','data-dsh-css':样式模块},*项列),)
