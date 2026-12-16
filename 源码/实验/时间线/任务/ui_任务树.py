'任务树。组可以折叠，叶子显示状态和进度'
from pywebbridge.元素 import (
    button,
    div,
    li,
    span,
    ul,
)
from .ui_状态色调 import 状态名
from ..外观.ui_进度 import 百分比文本,根进度
from ..样式_时间线 import 样式模块

__all__=['任务树','子任务','任务行']


class 任务行(li):
    '任务树的一条。有子任务时左边是折叠按钮'
    def __init__(自身,树,任务,折叠标识,选中,点任务,小数):
        '按任务算出这一行与它的子树'
        #有子任务时左边是折叠钮，叶子用状态点
        孩子们=子任务(树['tasks'],任务['id'])
        展开=任务['id'] not in 折叠标识
        行子=[]
        if len(孩子们)>0:
            def 切换(_事件=None,标识=任务['id']):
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
        #没有子任务时左边放状态点
        else:
            行子.append(span({
                'class':'timeline-leaf','data-dsh-css':样式模块,
                'data-status':任务['status'],
            },span({'class':'timeline-status-dot','data-dsh-css':样式模块})))
        标题子=[span({},任务['title'])]
        if 任务['note']:
            标题子.append(span({},状态名(任务['status'])+' · '+任务['note']))

        def 打开(_事件=None,标识=任务['id']):
            '打开这条任务的详情'
            点任务(标识,False)

        行子.append(button({
            'type':'button','class':'timeline-task-title','data-dsh-css':样式模块,
            '被点击时':打开,
        },*标题子))
        度量=根进度([任务])
        行子.append(span({'class':'timeline-percent','data-dsh-css':样式模块},
            百分比文本(度量['progress'],小数)))
        #展开的组再挂一层子行
        项子=[div({
            'class':'timeline-task',
            'data-dsh-css':样式模块,
            'data-status':任务['status'],
            'data-selected':'true' if 选中==任务['id'] else 'false',
        },*行子)]
        if len(孩子们)>0 and 展开:
            子行=[]
            for 子 in 孩子们:
                子行.append(任务行(树,子,折叠标识,选中,点任务,小数))
            项子.append(ul({},*子行))
        super().__init__({},*项子)


def 任务树(树,折叠标识,选中,点任务,小数):
    '画出一层根任务。折叠标识是这棵树收起的组'
    行们=[]
    for 任务 in 子任务(树['tasks'],None):
        行们.append(任务行(树,任务,折叠标识,选中,点任务,小数))
    return ul({'class':'timeline-tasks','data-dsh-css':样式模块},*行们)


def 子任务(任务表,父标识):
    '还在计划里、并且父亲是这个标识的任务'
    结果=[]
    for 任务 in 任务表:
        if 任务['parent']==父标识 and 任务['status']!='retired':
            结果.append(任务)
    return 结果
