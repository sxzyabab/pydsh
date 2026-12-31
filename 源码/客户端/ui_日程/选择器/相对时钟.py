'任务页和详情共用的相对时间时钟。用进程内的定时堆，不碰页面的 setInterval'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import time
lazy from ....工具.线程调度 import 线程调度器

__all__=['相对时钟周期毫秒','现在毫秒','安装相对时钟']

相对时钟周期毫秒=30000


def 现在毫秒()->int:
    '当前纪元毫秒'
    return int(time.time()*1000)


def 安装相对时钟(到点:可调用,周期毫秒:int=相对时钟周期毫秒)->可调用:
    '按周期重采样。返回停止函数，停止后不再排下一拍'
    已停=[False]
    取消=[None]

    def 跳动():
        '到点先叫醒业主，再排下一拍'
        if 已停[0]:
            return
        到点()
        if 已停[0]:
            return
        取消[0]=线程调度器.排期(周期毫秒,跳动)

    def 停止():
        '卸下这一只时钟，已排的下一拍会被撤销'
        已停[0]=True
        if 取消[0] is not None:
            取消[0]()
            取消[0]=None

    取消[0]=线程调度器.排期(周期毫秒,跳动)
    return 停止
