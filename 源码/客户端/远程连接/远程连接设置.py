'设置导航里的远程连接分区容器'
from __future__ import annotations
lazy from pywebbridge.元素 import div
lazy from ..ui_基础界面组件 import 组件
lazy from .样式_远程连接分区 import 样式模块,所有样式

__all__=['远程连接设置','样式模块','所有样式']

class 远程连接设置(组件):
    '先画正文槽，再画扩展槽'
    __样式表__=所有样式
    必需份额=('renderSlot',)

    def 渲染(自身)->object:
        '正文槽与扩展槽交回的节点直接进这棵壳'
        渲染=自身.属性['renderSlot']
        关=自身.属性.get('close')
        子=[]
        内容=渲染('settings.remoteConnection.content',{'close':关})
        if 内容 is not None:
            子.append(内容)
        扩展=渲染('settings.remoteConnection.extensions',{'close':关})
        if type(扩展) in (list,tuple):#扩展槽是 list 槽，交回一行一个节点
            for 项 in 扩展:
                子.append(项)
        elif 扩展 is not None:
            子.append(扩展)
        return div({'class':'settings','data-dsh-css':样式模块},*子)
