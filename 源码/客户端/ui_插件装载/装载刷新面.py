'插件装载的刷新、拆除与通用跑动'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import time
lazy from .装载存储 import 变化事件,刷新最短秒,动作失败提示,刷新失败提示
if 仅类型检查:
    from .装载存储 import 动作主体,取消提示

__all__=['装载刷新面']


class 装载刷新面:
    '刷新、拆除与在忙碌键下跑动作'

    def 拆除(自身):
        '停止发布，并丢掉晚到的结算'
        自身.已拆除=True
        自身.注册表读取=None
        自身.请求=None
        自身.代次=自身.代次+1

    def 确保(自身):
        '标签首次渲染时读 Host'
        if 自身.状态.状态=='idle':
            自身.加载()

    def 刷新(自身):
        '手动再读。转圈至少停 400 毫秒，不清已有卡片'
        if 自身.已拆除 or 自身.状态.刷新状态=='refreshing':
            return
        开始=time.time()
        自身.状态.刷新状态='refreshing'
        if isinstance(自身.状态.提示,刷新失败提示):
            自身.状态.提示=None
        自身.上下文.广播(变化事件)
        try:
            自身.加载()
        except Exception:
            自身.状态.状态='error'
            自身.上下文.广播(变化事件)
        finally:
            剩余=刷新最短秒-(time.time()-开始)
            if 剩余>0:
                time.sleep(剩余)
            自身.结算刷新()

    def 清高亮(自身):
        '丢掉列表高亮'
        if 自身.状态.高亮 is not None:
            自身.状态.高亮=None
            自身.上下文.广播(变化事件)

    def 关掉提示(自身):
        '丢掉这一条提示'
        自身.状态.提示=None
        自身.上下文.广播(变化事件)

    def 再给规格(自身,提示:取消提示|None=None):
        '放开这次请求，回到编辑，规格留下'
        自身.请求=None
        自身.状态.安装=自身.状态.安装.回规格()
        if 提示 is not None:
            自身.状态.提示=提示
        自身.上下文.广播(变化事件)

    def 跑(自身,忙碌键:str,主体:动作主体,动作:可调用):
        '在忙碌键下跑动作。失败变提示，事后重读'
        if 自身.已拆除 or 忙碌键 in 自身.状态.忙碌表:
            return
        自身.状态.加忙(忙碌键)
        自身.状态.提示=None
        自身.上下文.广播(变化事件)
        try:
            动作()
        except Exception as 错误:
            自身.状态.提示=动作失败提示.从错误(错误,主体.包名,主体.动作,自身.下一提示())
            自身.上下文.广播(变化事件)
        finally:
            自身.状态.去忙(忙碌键)
            自身.上下文.广播(变化事件)
        自身.加载()
