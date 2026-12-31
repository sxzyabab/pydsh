'一份报告的摘要和它包含的子报告'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import button,div
lazy from ..样式_时间线 import 样式模块
lazy from .ui_详情正文 import 详情正文视图
if 仅类型检查:
    from ..记录.校验报告 import 时间线报告

__all__=['报告详情视图']


class 报告链接(button):
    '子报告的链接'
    def __init__(自身,文字:str,按下:可调用):
        '文字是子报告首句或标识'
        super().__init__({
            'type':'button','class':'timeline-report-link','data-dsh-css':样式模块,
            '被点击时':按下,
        },文字)


class 报告详情视图:
    '报告摘要与子报告链接的界面构造'
    @staticmethod
    def 生成(报告:时间线报告,报告表:list,打开:可调用)->object:
        '摘要加上子报告链接'
        子节点=[详情正文视图.报告(报告)]
        if len(报告.子项)==0:
            return div({},*子节点)
        子节点.append(div({'class':'timeline-heading','data-dsh-css':样式模块},'包含的报告'))
        按标识={项.标识:项 for 项 in 报告表}
        for 标识 in 报告.子项:
            子=按标识.get(标识)
            if 子 is None:
                文字=标识
            else:
                首句=''
                if len(子.摘要.进展)>0:
                    首句=子.摘要.进展[0]
                文字=首句 or 标识

            def 点击_报告项(_事件:object=None,报告标识:str=标识):
                '打开这份子报告'
                打开(报告标识)

            子节点.append(报告链接(文字,点击_报告项))
        return div({},*子节点)
