'详情页顶上的返回和标题'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,h2
lazy from ..样式_时间线 import 样式模块

__all__=['详情头视图']


class 详情头视图:
    '详情页标题栏的界面构造'
    @staticmethod
    def 生成(标题:str,返回:可调用)->object:
        '返回回到列表，标题是任务或报告名'
        return div({'class':'timeline-detail-header','data-dsh-css':样式模块},
            button({
                'type':'button','class':'timeline-icon-button','data-dsh-css':样式模块,
                'aria-label':'返回','被点击时':返回,
            },'←'),
            h2({},标题),)
