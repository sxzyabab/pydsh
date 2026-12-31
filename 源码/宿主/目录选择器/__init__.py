'网页宿主让操作者选工作区目录。后端给出 native 或 browse，消费方按种类分支；未知种类藏起选择入口，而不是失败'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from . import 类型,异常
lazy from .类型 import 目录项,目录列表
lazy from .异常 import 目录选择器错误,目录不可读,目录已存在,目录创建失败
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '目录选择器',
    '目录选择器错误','目录不可读','目录已存在','目录创建失败',
    '目录项','目录列表',
]

class 目录选择器(服务):
    '子类实现 能力()。一个上下文只能有一个，能力对象保持同一身份'
    def __init__(自身,上下文:上下文):
        '以 directoryPicker 名安装服务'
        super().__init__(上下文,'directoryPicker')

    def 能力(自身)->object:
        '返回带种类的稳定能力对象。未知种类藏起选择入口'
        raise NotImplementedError

default=目录选择器
