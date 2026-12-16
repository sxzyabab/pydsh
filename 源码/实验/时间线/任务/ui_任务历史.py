'任务更改记录。完整详情仍在任务上，这里只显示修订预览'
from pywebbridge.元素 import div,li,ul
from ..策略.周期 import 格式化时长
from ..样式_时间线 import 样式模块

__all__=['任务历史']


class 弱化段(div):
    '更改记录里的一行灰字'
    def __init__(自身,文本):
        '只有文字不同'
        super().__init__({'class':'timeline-muted','data-dsh-css':样式模块},文本)


def 任务历史(任务,现在):
    '从新到旧列出修订'
    历史=list(任务.get('history') or [])
    if len(历史)==0:
        return div({'class':'timeline-task-history','data-dsh-css':样式模块},
            div({},'更改记录'),
            弱化段('暂无更改记录'),)
    项列=[]
    for 修订 in reversed(历史):
        子节点=[
            修订['title']+' · '+修订['status']+' · '+格式化时长(max(0,现在-修订['at'])),
        ]
        if 修订.get('note'):
            子节点.append(弱化段(修订['note']))
        项列.append(li({'class':'timeline-annotation','data-dsh-css':样式模块},*子节点))
    return div({'class':'timeline-task-history','data-dsh-css':样式模块},
        div({},'更改记录'),
        ul({'class':'timeline-annotation-list','data-dsh-css':样式模块},*项列),)
