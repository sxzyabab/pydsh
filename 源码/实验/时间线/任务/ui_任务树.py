'任务树。组可以折叠，叶子显示状态和进度'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import (
    button,
    div,
    li,
    span,
    ul,
)
lazy from .ui_状态色调 import 状态色调工具
lazy from ..外观.ui_进度 import 进度视图
lazy from ..样式_时间线 import 样式模块
if 仅类型检查:
    from ..记录.校验任务 import 时间线任务

__all__=['任务树视图','任务行']


class 任务行(li):
    '任务树的一条。有子任务时左边是折叠按钮'
    def __init__(自身,树:dict,任务:时间线任务,折叠标识:set,选中:object,点任务:可调用,小数:int):
        '按任务算出这一行与它的子树'
        孩子们=任务树视图.子任务(树['tasks'],任务.标识)
        展开=任务.标识 not in 折叠标识
        行子=[]
        if len(孩子们)>0:
            def 切换(_事件:object=None,标识:str=任务.标识):
                '交给外面的折叠动作'
                点任务(标识,True)

            行子.append(button({
                'type':'button',
                'class':'timeline-disclosure',
                'data-dsh-css':样式模块,
                'aria-expanded':'true' if 展开 else 'false',
                '被点击时':切换,
            },span({
                'class':'timeline-caret',
                'data-dsh-css':样式模块,
                'data-expanded':'true' if 展开 else 'false',
            },'›')))
        else:
            行子.append(span({
                'class':'timeline-leaf','data-dsh-css':样式模块,
                'data-status':任务.状态,
            },span({'class':'timeline-status-dot','data-dsh-css':样式模块})))
        标题子=[span({},任务.标题)]
        if 任务.笔记:
            标题子.append(span({},状态色调工具.状态名(任务.状态)+' · '+任务.笔记))

        def 打开(_事件:object=None,标识:str=任务.标识):
            '打开这条任务的详情'
            点任务(标识,False)

        行子.append(button({
            'type':'button','class':'timeline-task-title','data-dsh-css':样式模块,
            '被点击时':打开,
        },*标题子))
        度量=进度视图.根进度([任务])
        行子.append(span({'class':'timeline-percent','data-dsh-css':样式模块},
            进度视图.百分比文本(度量.进度,小数)))
        项子=[div({
            'class':'timeline-task',
            'data-dsh-css':样式模块,
            'data-status':任务.状态,
            'data-selected':'true' if 选中==任务.标识 else 'false',
        },*行子)]
        if len(孩子们)>0 and 展开:
            子行=[]
            for 子 in 孩子们:
                子行.append(任务行(树,子,折叠标识,选中,点任务,小数))
            项子.append(ul({},*子行))
        super().__init__({},*项子)


class 任务树视图:
    '任务树界面的根列表与子任务筛选'
    @staticmethod
    def 生成(树:dict,折叠标识:set,选中:object,点任务:可调用,小数:int)->object:
        '画出一层根任务。折叠标识是这棵树收起的组'
        行们=[]
        for 任务 in 任务树视图.子任务(树['tasks'],None):
            行们.append(任务行(树,任务,折叠标识,选中,点任务,小数))
        return ul({'class':'timeline-tasks','data-dsh-css':样式模块},*行们)

    @staticmethod
    def 子任务(任务表:list,父标识:str|None)->list:
        '还在计划里、并且父亲是这个标识的任务'
        结果=[]
        for 任务 in 任务表:
            if 任务.父级==父标识 and 任务.状态!='retired':
                结果.append(任务)
        return 结果
