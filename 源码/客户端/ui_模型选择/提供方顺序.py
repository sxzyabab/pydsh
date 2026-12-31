'撰写器和 /model 共用的提供方显示顺序'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from .规格 import 提供方规格

__all__=['提供方顺序工具']


class 提供方顺序工具:
    '模型提供方分组的显示顺序工具'

    @staticmethod
    def 排列模型提供方(分组列:tuple)->tuple:
        '账号和官方提供方排在前面，其余保持原来的相对顺序'
        def 排序键(分组:提供方规格)->int:
            '账号 0，官方 1，其余 2'
            标识=分组.标识
            if 标识=='deepseek-account':
                return 0
            if 标识=='deepseek-official':
                return 1
            return 2
        return tuple(sorted(分组列,key=排序键))
