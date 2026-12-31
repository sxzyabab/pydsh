'浮动窗格。每块浮动窗格正好一张标签，页眉是移动把手，右下角是缩放手柄'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import button,div,header
lazy from ...ui_基础界面组件 import 图标
lazy from ...ui_基础界面组件 import 组件
lazy from ..引擎.树 import 取标签,唯一标签标识,浮动矩形
lazy from .标签标题 import 标签标题
lazy from .渲染 import 停靠变了,类名,提示球,所有样式,样式模块
if 仅类型检查:
    from pywebbridge import 元素,JavaScript对象

__all__=['浮动窗','浮动收起锚','浮动关闭锚']

浮动收起锚前缀='--dsh-dockkit-float-dock-'#收回钮的 CSS 锚名，按窗格标识区分
浮动关闭锚前缀='--dsh-dockkit-float-close-'#关闭钮的 CSS 锚名，按窗格标识区分


def 浮动收起锚(窗格标识:str)->str:
    '这一块浮动窗收回钮的锚名'
    return 浮动收起锚前缀+窗格标识


def 浮动关闭锚(窗格标识:str)->str:
    '这一块浮动窗关闭钮的锚名'
    return 浮动关闭锚前缀+窗格标识


class 浮动页眉(header):
    '浮动窗格的页眉。整条都是移动把手，右端是收回，可关时再来一枚关闭'
    def __init__(自身,窗格:dict,标签表:dict,标题:object,可关:bool,动作:dict):
        '动作表给 按下、收回、关闭 三个处理函数。标题由调用方按嵌入方回调选好'
        收回锚名=浮动收起锚(窗格['id'])
        子=[
            div({'class':类名('tab','floatTitle'),'data-dsh-css':样式模块},标签标题(标题,None)),
            div({'class':'stripFill','data-dsh-css':样式模块}),
            div({'class':'dockTipHost','data-dsh-css':样式模块},
                button({
                    'type':'button',
                    'class':'iconButton',
                    'data-dsh-css':样式模块,
                    'aria-label':标签表['dockFloat'],
                    'data-dockkit-float-dock':窗格['id'],
                    'style':{'anchor-name':收回锚名},
                    '被点击时':动作['收回'],
                },图标('panel-left-16',{'class':'dockGlyph','data-dsh-css':样式模块})),
                提示球(收回锚名,标签表['dockFloat']),
            ),
        ]
        if 可关:
            关闭锚名=浮动关闭锚(窗格['id'])
            子.append(div({'class':'dockTipHost','data-dsh-css':样式模块},
                button({
                    'type':'button',
                    'class':'iconButton',
                    'data-dsh-css':样式模块,
                    'aria-label':标签表['closeTab'],
                    'data-dockkit-float-close':窗格['id'],
                    'style':{'anchor-name':关闭锚名},
                    '被点击时':动作['关闭'],
                },图标('close-16',{})),
                提示球(关闭锚名,标签表['closeTab'],标签表.get('closeTabKeys')),
            ))
        super().__init__({
            'class':类名('tabStrip','floatHeader'),
            'data-dsh-css':样式模块,
            'data-dockkit-float-grip':窗格['id'],
            '指针按下时':动作['按下'],
        },*子)


class 浮动窗(组件):
    '一块浮动面板。几何写在这个组件自己的根上，拖动时由表面直接改样式'
    __样式表__=所有样式
    __监听事件__=(停靠变了,)#浮动名单、矩形或活动窗变了就换这一块

    def 渲染(自身)->元素:
        '浮动面板：页眉、正文与右下角'
        状态=自身.属性['state']
        回调=自身.属性['callbacks']
        窗格标识=自身.属性['paneId']
        窗格=状态['nodes'][窗格标识]
        标签=取标签(状态,唯一标签标识(窗格))
        矩=浮动矩形(窗格)
        内容=回调['renderTab'](标签)
        身子=[] if 内容 == None else [内容]
        标题=标签['title']
        绘标题=回调.get('renderTabTitle')
        if 绘标题 != None:
            绘出的=绘标题(标签)
            if 绘出的 != None:
                标题=绘出的
        return div({
            'class':'float',
            'data-dsh-css':样式模块,
            'data-dockkit-float':窗格标识,
            'data-dockkit-float-active':'' if 状态['activePaneId']==窗格标识 else None,
            'tabIndex':-1,
            'style':{'position':'fixed','left':f'{矩["x"]}px','top':f'{矩["y"]}px',
                'width':f'{矩["width"]}px','height':f'{矩["height"]}px',
                'z-index':str(状态['floats'].index(窗格标识)+1)},
            '指针按下时':自身.按下面板,
        },
            浮动页眉(窗格,回调['labels'],标题,回调['canCloseTab'](标签['id']),
                {'按下':自身.按页眉,'收回':自身.收回,'关闭':自身.关闭}),
            div({'class':'floatBody','data-dsh-css':样式模块},*身子),
            div({'class':'floatResize','data-dsh-css':样式模块,
                'data-dockkit-float-resize':窗格标识,
                '指针按下时':自身.按角}),
        )

    def 按下面板(自身,_事件:JavaScript对象|None=None):
        '按在浮动面板上就聚焦它'
        状态=自身.属性['state']
        窗格标识=自身.属性['paneId']
        if 状态['activePaneId']!=窗格标识:
            自身.属性['callbacks']['onFocusPane'](窗格标识)

    def 按页眉(自身,事件:JavaScript对象):
        '页眉按下开始移动。按下不冒泡，免得又走一遍面板聚焦'
        事件.stopPropagation()
        自身.属性['callbacks']['onFloatGripPressed'](自身.属性['paneId'],事件)

    def 按角(自身,事件:JavaScript对象):
        '右下角按下开始缩放'
        事件.stopPropagation()
        自身.属性['callbacks']['onFloatResizePressed'](自身.属性['paneId'],事件)

    def 收回(自身,事件:JavaScript对象):
        '送回停靠树'
        事件.stopPropagation()
        自身.属性['callbacks']['onUnfloatPane'](自身.属性['paneId'])

    def 关闭(自身,事件:JavaScript对象):
        '关掉这张浮动标签'
        事件.stopPropagation()
        状态=自身.属性['state']
        窗格=状态['nodes'][自身.属性['paneId']]
        自身.属性['callbacks']['onCloseTab'](唯一标签标识(窗格))
