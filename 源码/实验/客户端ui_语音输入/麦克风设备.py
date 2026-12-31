'浏览器本地的麦克风偏好，设置预览和听写共用'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类

__all__=['麦克风设备','麦克风设备存储','麦克风变了']
麦克风变了='voice-input/microphone-changed'#麦克风设备存储一次写入广播一次
if 仅类型检查:
    from ...依赖.cordis import 上下文


@数据类
class 麦克风设备:
    '空标识跟随系统输入，标签只存浏览器给出的名字'
    标识:str=''
    标签:str=''


class 麦克风设备存储:
    '浏览器设备偏好的唯一主人。写入后广播 voice-input/microphone-changed'
    def __init__(自身,上下文:上下文):
        '状态就长在存储上'
        自身.上下文=上下文
        自身.状态=麦克风设备()

    def 读快照(自身)->麦克风设备:
        '当前偏好。两次变化之间是同一个对象'
        return 自身.状态

    def 设置(自身,设备:麦克风设备):
        '整份换掉预览和后续录音要用的设备'
        自身.状态.标识=设备.标识
        自身.状态.标签=设备.标签
        自身.上下文.广播(麦克风变了)
