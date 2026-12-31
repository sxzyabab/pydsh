'所有语音界面共用的一份宿主就绪镜像'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类

__all__=['就绪状态','就绪度存储','就绪变了']
就绪变了='voice-input/readiness-changed'#就绪度存储一次写入广播一次
if 仅类型检查:
    from ...依赖.cordis import 上下文


@数据类
class 就绪状态:
    '宿主目录、连接与传输错误分开'
    目录:object=None
    已连接:bool=False
    错误:str|None=None


class 就绪度存储:
    '所有语音界面共用的一份就绪。写入后广播 voice-input/readiness-changed'
    def __init__(自身,上下文:上下文):
        '状态就长在存储上'
        自身.上下文=上下文
        自身.状态=就绪状态()

    def 读快照(自身)->就绪状态:
        '当前就绪。两次变化之间是同一个对象'
        return 自身.状态

    def 连接(自身,目录:object):
        '连上并清掉上一次的错误'
        自身.状态.目录=目录
        自身.状态.已连接=True
        自身.状态.错误=None
        自身.上下文.广播(就绪变了)

    def 失败(自身,错误:object):
        '跟随失败只记下错误，不改写宿主目录'
        自身.状态.已连接=False
        自身.状态.错误=str(错误)
        自身.上下文.广播(就绪变了)
