'存储枢纽：具名后端注册表与已挂载的数据形态。枢纽自己不做 IO'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy from ...依赖.cordis import 服务
lazy from . import 异常,后端,注册表
lazy from .异常 import (
    存储错误,
    形态重复挂载错误,
    形态未挂载错误,
    介质格式错误,
    状态未知错误,
    版本不匹配错误,
)
lazy from .注册表 import 后端注册表
lazy from .后端 import 单元名正则,存储后端,键值单元描述符,键值单元,单元快照
if 仅类型检查:
    from ...依赖.cordis import 上下文

class 存储后端键工具:
    '拼出具名后端插件的生命周期服务键'

    @staticmethod
    def 存储后端服务键(名称:str)->str:
        '一个具名后端插件的生命周期服务键，供域层等注入，避免和注册表抢激活'
        return f'storage.backend.{名称}'


class 存储(服务):
    '枢纽。后端在 backend 下注册，形态用 mount 挂上'
    def __init__(自身,上下文:上下文):
        super().__init__(上下文,'storage')
        自身.backend=后端注册表()
        自身._形态={}

    def mount(自身,形态:str,设施:object)->可调用:
        '挂上一种数据形态，返回的函数卸掉这一次挂载'
        if 形态 in 自身._形态:
            raise 形态重复挂载错误(f"数据形态 '{形态}' 已经挂载")
        自身._形态[形态]=设施
        def 卸载():
            #旧的卸载函数不能卸掉后来挂上的同一形态
            if 形态 in 自身._形态 and 自身._形态[形态] is 设施:
                del 自身._形态[形态]
        return 卸载

    def form(自身,形态:str)->object:
        '取已挂载的数据形态'
        if 形态 not in 自身._形态:
            raise 形态未挂载错误(f"数据形态 '{形态}' 尚未挂载")
        return 自身._形态[形态]

__all__=[
    '异常','后端','注册表',
    '后端注册表','存储错误','介质格式错误','状态未知错误','版本不匹配错误','单元名正则',
    '存储后端','键值单元描述符','键值单元','单元快照','存储后端键工具','存储',
]
default=存储
