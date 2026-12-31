'''卡片正文表的读法。

表的形状与登记寿命由 交互.操作卡片 的 actionCards 服务定义：动作名到一条记录，
记录里的 render 是补好份额、交出正文实例的工厂。本包只按动作读它，不另存一份表，
也不自己广播变更。
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
__all__=['正文表读取']


class 正文表读取:
    '宿主登记的正文表里那一条工厂的两种用法：取工厂、认出它交的组件类'

    @staticmethod
    def 取渲染工厂(正文表:object,动作:object)->object:
        '这一动作登记的渲染工厂。表缺席或这个动作没登记时没有'
        if 正文表 is None:
            return None
        for 一项 in 正文表:
            if 一项.动作==动作:
                return 一项.正文类
        return None

    @staticmethod
    def 认组件类(工厂:可调用,份额:dict)->tuple:
        '''用第一份实例认出工厂交的组件类，以及工厂自己补进来的那几项份额。

        正文表交回的是工厂而不是类：工厂先补上自己的服务份额再交实例，而渲染器的
        子组件声明只认类。所以份额里本来没有的键，就是工厂自己带的那部分。'''
        样板=工厂(份额)
        return type(样板),{键:值 for 键,值 in 样板.属性.items() if 键 not in 份额}
