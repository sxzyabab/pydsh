'视图选择状态的读取：当前视图与待完成的视图请求'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ..会话.存储 import 会话草稿状态
__all__=['视图快照读取工具']


class 视图快照读取工具:
    '会话存储快照上的两个选择器。快照是会话存储的数据类，按点号读'

    @staticmethod
    def 读视图(快照:会话草稿状态)->object:
        '可观察钩子的选择器：当前选中的视图标识'
        return 快照.视图

    @staticmethod
    def 读视图请求(快照:会话草稿状态)->object:
        '可观察钩子的选择器：待完成的视图请求'
        return 快照.视图请求

