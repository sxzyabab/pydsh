'指针按下时量一次房间。拖动全程不再读页面，命中判定都在 Python 里算'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ..引擎.几何 import 半格可放,半格测量,分割下限
if 仅类型检查:
    from pywebbridge import JavaScript对象

__all__=['无矩形','矩形自','窗格矩形表']

无矩形={'x':0,'y':0,'width':0,'height':0}


@数据类(frozen=True)
class 窗格读数:
    '按下时量到的一块窗格。矩形仍是视口字典，几何函数按 x、y、width、height 读'
    标识:object
    矩形:dict
    条带:dict
    标签矩形:list
    行可放:bool
    列可放:bool


def 矩形自(元素:JavaScript对象|None)->dict:
    '元素的视口矩形。没有元素时是空矩形'
    if 元素 is None:
        return dict(无矩形)
    盒=元素.getBoundingClientRect()
    return {'x':盒.x,'y':盒.y,'width':盒.width,'height':盒.height}


def 窗格矩形表(根:JavaScript对象,挡住时隐藏分割:bool)->list:
    '''根下每块停靠窗格，连同条带与标签的矩形，连同半格可放的读数。
    一律视口坐标，与指针事件的 clientX/clientY 同一套。
    按下时量一次：结构在手势期间不变，变的只有指针位置。'''
    #每块窗格的矩形、条带、标签宽和分割按钮宽在这一下量进表
    表=[]
    for 窗格 in list(根.查询全部元素('[data-dockkit-pane]')):
        条=窗格.查询元素('[data-dockkit-strip]')
        标签列=[]
        for 标签 in list(窗格.查询全部元素('[data-dockkit-tab]')):
            标签列.append(矩形自(标签))
        填充=窗格.查询元素('[data-dockkit-strip-fill]')
        控件=窗格.查询元素('[data-dockkit-split-button]')
        条矩=无矩形 if 条 is None else 矩形自(条)
        标签宽=0
        if len(标签列)>0:
            末=标签列[len(标签列)-1]
            标签宽=末['x']+末['width']-标签列[0]['x']
        控件宽=0
        if 控件 != None and 挡住时隐藏分割:
            控件宽=矩形自(控件)['width']
        可放=半格可放(半格测量(
            窗格矩形=矩形自(窗格),
            条带矩形=条矩,
            标签宽=标签宽,
            填充宽=0 if 填充 is None else 矩形自(填充)['width'],
            控件宽=控件宽,
        ),分割下限)
        表.append(窗格读数(
            标识=窗格.getAttribute('data-dockkit-pane'),
            矩形=矩形自(窗格),
            条带=条矩,
            标签矩形=标签列,
            行可放=可放.可行分割,
            列可放=可放.可列分割,
        ))
    return 表
