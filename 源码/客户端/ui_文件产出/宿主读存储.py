'按地址缓存宿主记录。连接换了就清空'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类,field as 字段
lazy from .审阅存储 import 变化事件
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['宿主读存储','读取策略','读取状态']


@数据类(frozen=True)
class 读取策略:
    '''一种记录怎么读。
    加载态与失败态是发布进快照的两个状态名，
    可重试为真时，已经停在失败态的地址下次会再读一次。'''
    加载态:str
    失败态:str
    可重试:bool


@数据类
class 读取状态:
    '按地址保存的读取结果'
    按址:dict[str,object]=字段(default_factory=dict)


class 宿主读存储:
    '''一种记录的读取。
    这个网页引擎不再通过浏览器请求宿主，读一次就发布失败态。'''
    def __init__(自身,策略:读取策略,上下文:上下文):
        '记下策略、广播上下文与按地址的状态'
        自身.策略=策略
        自身.上下文=上下文
        自身.状态=读取状态()

    def 读快照(自身)->读取状态:
        '当前状态。两次变化之间是同一个对象'
        return 自身.状态

    def 加载网址(自身,网址:str):
        '已有记录且策略不让重读就保持，否则发布加载态再读'
        当前=None
        if 网址 in 自身.状态.按址:
            当前=自身.状态.按址[网址]
        if 当前 is not None and 自身.要重读(当前) is not True:
            return
        自身.写(网址,自身.策略.加载态)
        自身.写(网址,自身.策略.失败态)

    def 要重读(自身,当前:object)->bool:
        '只有可重试的读取才把失败态当还没读过'
        if 自身.策略.可重试 is not True:
            return False
        return 当前==自身.策略.失败态

    def 写(自身,网址:str,状态:object):
        '发布一个地址的状态。换一份新快照，订阅者按身份比'
        按址=dict(自身.状态.按址)
        按址[网址]=状态
        自身.状态=读取状态(按址)
        自身.上下文.广播(变化事件)

    def 重置(自身):
        '丢掉全部状态'
        自身.状态=读取状态()
        自身.上下文.广播(变化事件)
