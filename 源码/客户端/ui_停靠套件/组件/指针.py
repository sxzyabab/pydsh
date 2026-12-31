'停靠面和浮动层共用的指针占用。文档上的三个监听才是手势本身'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
if 仅类型检查:
    from pywebbridge import JavaScript对象

__all__=['使用手势']


def 使用手势(能力:object,复位:可调用)->dict:
    '一次只跟一个指针。松开、取消或新的按下都会结束。返回开始与拆除'
    飞行={'当前':None}

    def 拆除():
        '卸掉还在飞的监听，不清预览'
        当前=飞行['当前']
        飞行['当前']=None
        if 当前 != None:
            当前['停']()

    def 开始(指针标识:int,跟随:dict):
        '从这次按下开始跟这个指针'
        上一=飞行['当前']
        if 上一 != None:
            上一['结束']()

        def 移动(事件:JavaScript对象):
            '只认这一根指针的移动'
            if 事件.pointerId != 指针标识:
                return
            跟随['move'](事件)

        def 卸监听():
            '摘掉三个文档监听'
            能力.摘页面事件('pointermove',移动)
            能力.摘页面事件('pointerup',抬起)
            能力.摘页面事件('pointercancel',取消)

        def 落定():
            '清掉飞行记录并让组件收起预览'
            飞行['当前']=None
            复位()

        def 抬起(事件:JavaScript对象):
            '松开：先结束手势和预览，再交给跟随'
            if 事件.pointerId != 指针标识:
                return
            卸监听()
            落定()
            跟随['up'](事件)

        def 取消(事件:JavaScript对象):
            '指针被取消时只收起，不结算'
            if 事件.pointerId != 指针标识:
                return
            卸监听()
            落定()

        def 停():
            '卸掉三个文档监听'
            卸监听()

        def 结束():
            '新的按下挤掉这一笔时，先卸监听再收起预览'
            停()
            落定()

        #监听挂在文档上：按住的那个节点会在拖动中整棵换新，挂在它上面的监听会随它一起走
        能力.监听页面事件('pointermove',移动)
        能力.监听页面事件('pointerup',抬起)
        能力.监听页面事件('pointercancel',取消)
        飞行['当前']={'停':停,'结束':结束}

    return {'开始':开始,'拆除':拆除}
