'时间线的指针手势：拖选、平移、滚轮缩放与更早历史。按下后听整页的指针事件'
from __future__ import annotations
lazy import math
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .时间线辅助 import (
    时间区间,时间线区间工具,最小拖动像素,最小缩放操作数,
)
if 仅类型检查:
    from .时间线 import 时间线模型,时间线跨度

__all__=['时间线手势']


@dataclass(frozen=True)
class 悬停点:
    '指针在轨道上的比例，以及按下时命中的记录下标'
    比例:object
    记录下标:object=None


@dataclass(frozen=True)
class 拖选点:
    '左键拖选按下时的指针、锚时间和命中记录'
    指针:object
    锚时:object
    锚横:object
    记录下标:object


@dataclass(frozen=True)
class 手势域:
    '一次更新记下的轨道环境：模型、域起止、全长、模式与属性'
    模型:object
    域起:object
    域长:object
    全长:object
    模式:str
    属性:object


class 时间线手势:
    '时间线指针手势、滚轮缩放与更早历史'
    def 取轨道(自身)->object|None:
        '时间线轨道。从这一棵根里找，多份时间线并存时不会串到别人'
        if 自身.根 == None:
            return None
        return 自身.根.查询元素('[data-timeline-track]')

    def 记指针(自身,记录下标:object)->可调用:
        '记录条自己的按下监听：把落点写进实例，轨道的同一次事件按它认记录'
        def 记下(事件:object):
            '这一条被按下'
            自身.指针记录=记录下标
        return 记下

    def 抽指针记录(自身)->object|None:
        '读一次记录条的落点就清掉，免得上一次的值漏给下一次'
        记录=自身.指针记录
        自身.指针记录=None
        return 记录

    def 比例于(自身,事件:object)->object:
        '指针在轨道上的位置。轨道按空标记现查，不留节点'
        轨道=自身.取轨道()
        if 轨道 is None:
            return 0
        矩形=轨道.getBoundingClientRect()
        宽=矩形.width if 矩形.width else 1
        return 时间线区间工具.钳制比例((事件.clientX-矩形.left)/max(1,宽))

    def 挂窗口(自身):
        '按下后把这笔手势的移动与松开挂到这一页上'
        能力=自身.属性['页面能力']
        自身.手势监听=[
            ('pointermove',自身.手势移动),
            ('pointerup',自身.手势抬起),
            ('pointercancel',自身.手势取消),
        ]
        for 名,回调 in 自身.手势监听:
            能力.监听页面事件(名,回调)
        自身.拆手势=自身.摘窗口

    def 摘窗口(自身):
        '手势结束，把三个监听摘掉'
        if len(自身.手势监听)==0:
            return
        能力=自身.属性['页面能力']
        for 名,回调 in 自身.手势监听:
            能力.摘页面事件(名,回调)
        自身.手势监听=[]
        自身.拆手势=None

    def 更新手势(自身,轨属性:dict,属性:dict,模型:时间线模型,域起:object,域长:object,全长:object,模式:str,最小选区:object):
        '把拖选、平移、缩放与清空写进轨道属性。滚轮记在 手势域，根上的监听只挂一次'
        自身.手势域=手势域(
            模型=模型,域起=域起,域长=域长,全长=全长,模式=模式,属性=属性,
        )
        自身.手势属性=属性
        自身.手势模型=模型
        自身.手势域起=域起
        自身.手势域长=域长
        自身.手势最小选区=最小选区
        轨属性['指针按下时']=自身.手势按下
        轨属性['指针取消时']=自身.手势取消
        轨属性['指针离开时']=自身.手势离开
        轨属性['被双击时']=自身.手势双击
        轨属性['上下文菜单时']=自身.手势右键
        轨属性['键按下时']=自身.按键

    def 手势按下(自身,事件:object):
        '左键拖选，右键平移'
        按到记录=自身.抽指针记录()
        if 事件.button==2:
            自身.平移={
                'anchorClientX':事件.clientX,
                'anchorStart':自身.手势域起,
                'moved':False,
                'pannable':自身.视口 is not None,
                'pointerId':事件.pointerId,
            }
            if 自身.视口 is not None:
                自身.动画视口=False
            自身.平移中=True
            自身.挂窗口()
            自身.刷新()
            return
        if 事件.button!=0:
            return
        比例=自身.比例于(事件)
        锚时=自身.手势域起+比例*自身.手势域长
        自身.悬停=悬停点(比例=比例,记录下标=按到记录)
        自身.拖动=拖选点(
            指针=事件.pointerId,
            锚时=锚时,
            锚横=事件.clientX,
            记录下标=按到记录,
        )
        自身.挂窗口()
        自身.草稿=时间区间(起点=锚时,终点=锚时)
        自身.刷新()

    def 手势移动(自身,事件:object):
        '拖选或平移视口'
        移到记录=自身.抽指针记录()
        比例=自身.比例于(事件)
        自身.悬停=悬停点(比例=比例,记录下标=移到记录)
        平移=自身.平移
        if 平移 is not None and 平移.get('pointerId')==事件.pointerId:
            if abs(事件.clientX-平移['anchorClientX'])>=最小拖动像素:
                平移['moved']=True
            if not 平移['pannable']:
                自身.刷新()
                return
            矩形=自身.取轨道().getBoundingClientRect()
            差=(事件.clientX-平移['anchorClientX'])/max(1,矩形.width or 1)
            下一=min(
                max(平移['anchorStart']-差*自身.手势域长,自身.手势模型.起点),
                自身.手势模型.终点-自身.手势域长,
            )
            自身.视口=时间区间(起点=下一,终点=下一+自身.手势域长)
            自身.刷新()
            return
        拖=自身.拖动
        if 拖 is None or 拖.指针!=事件.pointerId:
            自身.刷新()
            return
        自身.草稿=时间线区间工具.有序区间(拖.锚时,自身.手势域起+比例*自身.手势域长)
        自身.刷新()

    def 手势抬起(自身,事件:object):
        '松手后提交选区或点选记录'
        平移=自身.平移
        if 平移 is not None and 平移.get('pointerId')==事件.pointerId:
            动过=平移['moved'] or abs(事件.clientX-平移['anchorClientX'])>=最小拖动像素
            自身.平移=None
            自身.平移中=False
            自身.摘窗口()
            if not 动过 and callable(自身.手势属性.get('onRangeChange')):
                自身.手势属性['onRangeChange'](None)
            自身.刷新()
            return
        拖=自身.拖动
        if 拖 is None or 拖.指针!=事件.pointerId:
            return
        比例=自身.比例于(事件)
        点时=自身.手势域起+比例*自身.手势域长
        选定=时间线区间工具.有序区间(拖.锚时,点时)
        自身.悬停=悬停点(比例=比例)
        自身.拖动=None
        自身.草稿=None
        自身.摘窗口()

        #点在记录上就选那条；否则提交区间，点击再聚焦最近一条
        是点击=abs(事件.clientX-拖.锚横)<最小拖动像素
        if 是点击 and 拖.记录下标 is not None:
            点中=时间线手势.按找跨度(自身.手势模型.跨度列,拖.记录下标)
            if 点中 is not None:
                if callable(自身.手势属性.get('onRangeChange')):
                    自身.手势属性['onRangeChange'](None)
                if callable(自身.手势属性.get('onRecordSelect')):
                    自身.手势属性['onRecordSelect'](点中.下标)
                自身.刷新()
                return
        if 选定.终点-选定.起点<自身.手势最小选区:
            中心=选定.起点 if 是点击 else (选定.起点+选定.终点)/2
            提交=时间线区间工具.居中区间(
                中心,自身.手势最小选区,自身.手势模型.起点,自身.手势模型.终点,
            )
        else:
            提交=选定
        if callable(自身.手势属性.get('onRangeChange')):
            自身.手势属性['onRangeChange'](提交)
        if 是点击 and len(自身.手势模型.跨度列)>0:
            最近=时间线手势.最近跨度(自身.手势模型.跨度列,选定.起点)
            if callable(自身.手势属性.get('onRecordFocus')):
                自身.手势属性['onRecordFocus'](最近.下标)
        自身.刷新()

    @staticmethod
    def 按找跨度(跨度列:tuple,下标:object)->时间线跨度|None:
        '按记录下标找那条跨度；没有则 None'
        for 跨度 in 跨度列:
            if 跨度.下标==下标:
                return 跨度
        return None

    @staticmethod
    def 最近跨度(跨度列:tuple,时刻:object)->时间线跨度:
        '离某个时刻最近的一条跨度'
        最近=跨度列[0]
        最近距=0 if 最近.起点<=时刻<=最近.终点 else min(abs(时刻-最近.起点),abs(时刻-最近.终点))
        for 跨度 in 跨度列:
            if 跨度.起点<=时刻<=跨度.终点:
                距=0
            elif 时刻<跨度.起点:
                距=跨度.起点-时刻
            else:
                距=时刻-跨度.终点
            if 距<最近距:
                最近=跨度
                最近距=距
        return 最近

    def 手势取消(自身,事件:object|None=None):
        '指针取消时丢掉草稿，不结算'
        自身.拖动=None
        自身.平移=None
        自身.草稿=None
        自身.悬停=None
        自身.平移中=False
        自身.摘窗口()
        自身.刷新()

    def 手势离开(自身,事件:object|None=None):
        '没有手势时清掉悬停'
        if 自身.拖动 is None and 自身.平移 is None:
            自身.悬停=None
            自身.刷新()

    def 手势双击(自身,事件:object):
        '双击清掉选区'
        事件.preventDefault()
        if callable(自身.手势属性.get('onRangeChange')):
            自身.手势属性['onRangeChange'](None)

    def 手势右键(自身,事件:object):
        '右键留给平移，不弹菜单'
        事件.preventDefault()

    def 按键(自身,事件:object):
        'Escape 清掉选区'
        属性=自身.属性
        if 事件.key!='Escape' or 属性.get('range') is None:
            return
        事件.preventDefault()
        if callable(属性.get('onRangeChange')):
            属性['onRangeChange'](None)

    def 滚轮(自身,事件:object):
        '以指针为锚缩放视口。轨道按空标记现查'
        域=自身.手势域
        轨道=自身.取轨道()
        if 域 is None or 轨道 is None:
            return
        事件.preventDefault()
        矩形=轨道.getBoundingClientRect()
        比例=时间线区间工具.钳制比例((事件.clientX-矩形.left)/max(1,矩形.width or 1))
        自身.动画视口=False
        下限=min(最小缩放操作数 if 域.模式=='sequence' else 20,域.全长)
        下一长=min(域.全长,max(下限,域.域长*math.exp(事件.deltaY*0.0015)))
        if 下一长>=域.全长*0.999:
            自身.视口=None
        else:
            锚时=域.域起+比例*域.域长
            下一=min(max(锚时-比例*下一长,域.模型.起点),域.模型.终点-下一长)
            自身.视口=时间区间(起点=下一,终点=下一+下一长)
        自身.刷新()

    def 清悬停(自身):
        '边界按钮悬停时不画十字线'
        自身.悬停=None
        自身.刷新()

    def 加载更早(自身)->bool|None:
        '再要一页更早历史。调用是同步的'
        回调=自身.属性.get('onLoadEarlier')
        if not callable(回调) or 自身.加载更早中:
            return None
        自身.加载更早中=True
        自身.刷新()
        try:
            return 回调()
        finally:
            自身.加载更早中=False
            自身.刷新()
