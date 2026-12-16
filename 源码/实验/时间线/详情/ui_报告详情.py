'一份报告的摘要和它包含的子报告'
from pywebbridge.元素 import button,div
from ..样式_时间线 import 样式模块
from .ui_详情正文 import 报告详情正文

__all__=['报告详情']


class 报告链接(button):
    '子报告的链接'
    def __init__(自身,文字,按下):
        '文字是子报告首句或标识'
        super().__init__({
            'type':'button','class':'timeline-report-link','data-dsh-css':样式模块,
            '被点击时':按下,
        },文字)


def 报告详情(报告,报告表,打开):
    '摘要加上子报告链接'
    子节点=[报告详情正文(报告)]
    if len(报告['children'])==0:
        return div({},*子节点)
    子节点.append(div({'class':'timeline-heading','data-dsh-css':样式模块},'包含的报告'))
    按标识={项['id']:项 for 项 in 报告表}
    for 标识 in 报告['children']:
        子=按标识.get(标识)
        if 子 is None:
            文字=标识
        else:
            首句=''
            if len(子['summary']['progress'])>0:
                首句=子['summary']['progress'][0]
            文字=首句 or 标识

        def 点击_报告项(_事件=None,报告标识=标识):
            '打开这份子报告'
            打开(报告标识)

        子节点.append(报告链接(文字,点击_报告项))
    return div({},*子节点)
