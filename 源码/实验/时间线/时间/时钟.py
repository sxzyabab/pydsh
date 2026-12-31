'整个插件一份对齐到分钟的钟。迟到的定时会重新对准下一分钟'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from ....工具.线程调度 import 线程调度器
lazy from ..策略.策略 import 分钟毫秒,策略工具
lazy from ....基础设施.通用工具 import 当前毫秒

__all__=['分钟钟']


class 分钟钟:
    '每次把当前分钟交给更新，返回停止函数'
    @staticmethod
    def 启动(更新:可调用)->可调用:
        '每次把当前分钟交给更新。返回停止函数'
        盒子={'取消':None,'已停':False}

        def 滴答():
            '写出这一分钟，并排下一分钟的起点'
            if 盒子['已停']:
                return
            更新(策略工具.对齐分钟(当前毫秒()))
            剩余=分钟毫秒-(当前毫秒()%分钟毫秒)
            if 剩余<=0:
                剩余=分钟毫秒
            盒子['取消']=线程调度器.排期(剩余,滴答)

        首次=分钟毫秒-(当前毫秒()%分钟毫秒)
        if 首次<=0:
            首次=分钟毫秒
        盒子['取消']=线程调度器.排期(首次,滴答)

        def 停止():
            '卸下时不再跳下一分钟'
            盒子['已停']=True
            if 盒子['取消'] is not None:
                盒子['取消']()
                盒子['取消']=None

        return 停止
