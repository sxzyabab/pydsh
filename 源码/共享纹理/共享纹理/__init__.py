'''宿主把 GPU 帧交给展示宿主呈现，服务名 sharedTexture，同一时刻只有一个认领者。本仓库不接界面半边，装载器入口 应用 不登记服务，因此没有默认导出。'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务

lazy from . import 异常,类型
lazy from .异常 import 共享纹理错误
lazy from .类型 import 共享纹理帧租约
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '应用',
    '共享纹理',
    '共享纹理认领',
    '共享纹理能力',
    '共享纹理帧租约',
    '共享纹理错误',
]

@数据类
class 共享纹理能力:
    '展示宿主现在是否呈现共享纹理；不支持时 原因 说明是哪一种'
    支持:bool
    原因:str=None

class 共享纹理认领:
    '一次独占认领。释放或作用域拆除时结束，之后操作一律拒绝'
    def 查询能力(自身,超时毫秒:int):
        '展示宿主现在是否呈现共享纹理；合成掉到 CPU 之后支持会结束，丢失后要重新问'
        raise NotImplementedError('共享纹理认领由展示宿主实现')

    def 获取原生提交句柄(自身,超时毫秒:int):
        '连接丢失后提交返回已断开。未结算最多 128 帧，见 dsh_shared_texture_sink_v2'
        raise NotImplementedError('共享纹理认领由展示宿主实现')

    def 获取适配器标识(自身,超时毫秒:int):
        'Windows 上 Chromium 显卡标识，形如 0:1234；其它情况为 None，且不开连接'
        raise NotImplementedError('共享纹理认领由展示宿主实现')

    def 释放(自身):
        '提前结束认领；重复调用和之后的拆除都不做事'
        raise NotImplementedError('共享纹理认领由展示宿主实现')

class 共享纹理(服务):
    '登记为 sharedTexture。认领的并发和原生传输由展示宿主子类实现'
    def __init__(自身,上下文:上下文):
        '以 sharedTexture 登记'
        super().__init__(上下文,'sharedTexture')

    def 认领(自身):
        '取走唯一认领；已被占用或调用方作用域不活跃时抛 共享纹理错误'
        raise NotImplementedError('共享纹理由展示宿主实现')

def 应用(上下文:上下文):
    '空入口：装载器要这一行，本仓库不在这里登记服务'
    return
